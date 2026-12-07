"""
Course materials: teachers upload PDF/DOCX files; the server turns them into
searchable chunks in the background (see app/ingest/pipeline.py).

Who can do what:
- Teacher of the course (or admin): upload, list all, open, delete, reprocess,
  publish / schedule / hide. New uploads are hidden until the teacher publishes them.
- Enrolled student: open materials that are ready and published; the list also shows
  scheduled ones (locked, with their unlock time) but their files stay closed.
- Anyone else: 404, as with courses.
"""

import hashlib
import secrets
from datetime import UTC, datetime
from typing import Annotated

from fastapi import (
    APIRouter,
    BackgroundTasks,
    File,
    HTTPException,
    Query,
    Response,
    UploadFile,
    status,
)
from sqlalchemy import select

from app.api.courses import can_manage, get_managed_course, get_visible_course
from app.api.deps import CurrentUser, DbSession
from app.core.config import get_settings
from app.core.storage import get_storage
from app.ingest.pipeline import process_material
from app.models import Chunk, Course, Material, MaterialStatus, User
from app.schemas.material import ChunkOut, MaterialOut, PublishRequest

router = APIRouter(prefix="/courses/{course_id}/materials", tags=["materials"])

# Extension → (first bytes every such file starts with, content type for downloads).
# Checking the first bytes stops e.g. a renamed .exe from being accepted as a PDF.
_FILE_TYPES = {
    "pdf": (b"%PDF-", "application/pdf"),
    "docx": (
        b"PK\x03\x04",  # DOCX is a ZIP archive
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ),
}
_READ_BLOCK = 1024 * 1024  # copy uploads 1 MB at a time


def _get_material(db: DbSession, course: Course, material_id: int, user: User) -> Material:
    material = db.get(Material, material_id)
    if material is None or material.course_id != course.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="material_not_found")
    # Students only open files that are ready and published (not hidden, not scheduled).
    if not can_manage(user, course) and not material.is_visible(datetime.now(UTC)):
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="material_not_found")
    return material


@router.get("", response_model=list[MaterialOut])
def list_materials(course_id: int, user: CurrentUser, db: DbSession) -> list[Material]:
    course = get_visible_course(db, course_id, user)
    query = select(Material).where(Material.course_id == course.id).order_by(Material.created_at)
    if not can_manage(user, course):
        # Published or scheduled; scheduled ones come back locked (visible_now = false).
        query = query.where(
            Material.status == MaterialStatus.ready, Material.published_at.is_not(None)
        )
    return list(db.scalars(query))


@router.post("/publish", response_model=list[MaterialOut])
def publish_materials(
    course_id: int, data: PublishRequest, user: CurrentUser, db: DbSession
) -> list[Material]:
    """Show files to students now, at a later time (scheduled unlock), or hide them
    again (`published_at: null`). Works for one file or many at once."""
    course = get_managed_course(db, course_id, user)
    materials = list(
        db.scalars(
            select(Material).where(
                Material.course_id == course.id, Material.id.in_(data.material_ids)
            )
        )
    )
    if len(materials) != len(set(data.material_ids)):
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="material_not_found")
    for material in materials:
        material.published_at = data.published_at
    db.commit()
    return sorted(materials, key=lambda m: (m.created_at, m.id))


@router.post("", response_model=MaterialOut, status_code=status.HTTP_202_ACCEPTED)
def upload_material(
    course_id: int,
    file: Annotated[UploadFile, File()],
    background: BackgroundTasks,
    user: CurrentUser,
    db: DbSession,
) -> Material:
    """Save the file, answer right away (202 = accepted), and process it in the background."""
    course = get_managed_course(db, course_id, user)
    settings = get_settings()

    filename = (file.filename or "file").replace("\\", "/").split("/")[-1][:255]
    file_type = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if file_type not in _FILE_TYPES:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail="unsupported_file_type")
    magic, _ = _FILE_TYPES[file_type]

    # Copy to a staging file block by block (never the whole file in memory), hashing
    # and counting as we go, and give up as soon as it is too big. Only a checked file
    # goes to storage (disk or bucket).
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    stored_name = f"{secrets.token_hex(16)}.{file_type}"
    path = settings.upload_dir / f"{stored_name}.part"
    max_bytes = settings.max_upload_mb * 1024 * 1024
    sha, size, first = hashlib.sha256(), 0, b""
    try:
        with path.open("wb") as out:
            while block := file.file.read(_READ_BLOCK):
                if not first:
                    first = block[: len(magic)]
                size += len(block)
                if size > max_bytes:
                    raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, detail="file_too_large")
                sha.update(block)
                out.write(block)
        if size == 0:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="empty_file")
        if first != magic:
            raise HTTPException(
                status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail="unsupported_file_type"
            )
        content_hash = sha.hexdigest()
        duplicate = db.scalar(
            select(Material.id).where(
                Material.course_id == course.id, Material.content_hash == content_hash
            )
        )
        if duplicate is not None:
            raise HTTPException(status.HTTP_409_CONFLICT, detail="duplicate_material")
        get_storage().put(stored_name, path, _FILE_TYPES[file_type][1])
    except BaseException:
        path.unlink(missing_ok=True)  # don't leave half-saved or rejected files behind
        raise

    material = Material(
        course_id=course.id,
        uploaded_by_id=user.id,
        filename=filename,
        stored_name=stored_name,
        file_type=file_type,
        size_bytes=size,
        content_hash=content_hash,
        status=MaterialStatus.processing,
    )
    db.add(material)
    db.commit()
    db.refresh(material)
    background.add_task(process_material, material.id)
    return material


@router.get("/{material_id}", response_model=MaterialOut)
def get_material(course_id: int, material_id: int, user: CurrentUser, db: DbSession) -> Material:
    course = get_visible_course(db, course_id, user)
    return _get_material(db, course, material_id, user)


@router.get("/{material_id}/chunks", response_model=list[ChunkOut])
def list_material_chunks(
    course_id: int,
    material_id: int,
    user: CurrentUser,
    db: DbSession,
    page: Annotated[int | None, Query(ge=1)] = None,
) -> list[Chunk]:
    """What the AI read from this file (optionally one page) — for the teacher to check."""
    course = get_managed_course(db, course_id, user)
    material = _get_material(db, course, material_id, user)
    query = select(Chunk).where(Chunk.material_id == material.id).order_by(Chunk.position)
    if page is not None:
        query = query.where(Chunk.page == page)
    return list(db.scalars(query))


@router.get("/{material_id}/file")
def open_material_file(
    course_id: int, material_id: int, user: CurrentUser, db: DbSession
) -> Response:
    """The original file. PDFs open in the browser; `#page=N` jumps to a page."""
    course = get_visible_course(db, course_id, user)
    material = _get_material(db, course, material_id, user)
    try:
        return get_storage().response(
            material.stored_name,
            media_type=_FILE_TYPES[material.file_type][1],
            filename=material.filename,
            inline=material.file_type == "pdf",
        )
    except FileNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="material_not_found") from None


@router.delete("/{material_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_material(course_id: int, material_id: int, user: CurrentUser, db: DbSession) -> Response:
    course = get_managed_course(db, course_id, user)
    material = _get_material(db, course, material_id, user)
    key = material.stored_name
    db.delete(material)  # its chunks are deleted too (ON DELETE CASCADE)
    db.commit()
    get_storage().delete(key)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{material_id}/reprocess", response_model=MaterialOut, status_code=202)
def reprocess_material(
    course_id: int,
    material_id: int,
    background: BackgroundTasks,
    user: CurrentUser,
    db: DbSession,
) -> Material:
    """Run ingestion again, e.g. after a failure or when chunking settings changed."""
    course = get_managed_course(db, course_id, user)
    material = _get_material(db, course, material_id, user)
    if material.status == MaterialStatus.processing:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="material_processing")
    material.status = MaterialStatus.processing
    material.error = None
    db.commit()
    db.refresh(material)
    background.add_task(process_material, material.id)
    return material
