"""
Course materials: teachers upload PDF/DOCX files; the server turns them into
searchable chunks in the background (see app/ingest/pipeline.py).

Who can do what:
- Teacher of the course (or admin): upload, list all, open, delete, reprocess,
  publish / schedule / hide, set kind (book / lecture / lab / assignment) and semester week.
  New lectures and labs are hidden until the teacher publishes them (now, at a time,
  or at the start of their week); books are open to students at once.
- Enrolled student: open materials that are ready and published; the list also shows
  scheduled ones (locked, with their unlock time) but their files stay closed.
- Anyone else: 404, as with courses.
"""

from datetime import UTC, datetime
from typing import Annotated

from fastapi import (
    APIRouter,
    BackgroundTasks,
    File,
    Form,
    HTTPException,
    Query,
    Response,
    UploadFile,
    status,
)
from sqlalchemy import select

from app.api.courses import can_manage, get_managed_course, get_visible_course
from app.api.deps import CurrentUser, DbSession
from app.core.semester import week_start
from app.core.storage import get_storage
from app.core.uploads import FILE_TYPES, stage_upload
from app.core.work import release_work, sync_work
from app.ingest.pipeline import process_material
from app.models import SEMESTER_WEEKS, Chunk, Course, Material, MaterialKind, MaterialStatus, User
from app.schemas.material import (
    ChunkOut,
    MaterialOut,
    MaterialUpdate,
    PublishByWeekRequest,
    PublishRequest,
)

router = APIRouter(prefix="/courses/{course_id}/materials", tags=["materials"])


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
        if material.kind == MaterialKind.book:
            continue  # books are always open to students
        material.published_at = data.published_at
    db.commit()
    return sorted(materials, key=lambda m: (m.created_at, m.id))


@router.post("/publish-by-week", response_model=list[MaterialOut])
def publish_by_week(
    course_id: int, data: PublishByWeekRequest, user: CurrentUser, db: DbSession
) -> list[Material]:
    """Each lecture / lab opens by itself at the start of its semester week
    (week 1 = the course's `starts_on`). Books are left as they are (always open)."""
    course = get_managed_course(db, course_id, user)
    if course.starts_on is None:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="semester_start_missing")
    materials = list(
        db.scalars(
            select(Material).where(
                Material.course_id == course.id, Material.id.in_(data.material_ids)
            )
        )
    )
    if len(materials) != len(set(data.material_ids)):
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="material_not_found")
    todo = [m for m in materials if m.kind != MaterialKind.book]
    if any(m.week is None for m in todo):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail="week_missing")
    for material in todo:
        material.published_at = week_start(course.starts_on, material.week)
    db.commit()
    return sorted(materials, key=lambda m: (m.created_at, m.id))


@router.post("", response_model=MaterialOut, status_code=status.HTTP_202_ACCEPTED)
def upload_material(
    course_id: int,
    file: Annotated[UploadFile, File()],
    background: BackgroundTasks,
    user: CurrentUser,
    db: DbSession,
    kind: Annotated[MaterialKind, Form()] = MaterialKind.lecture,
    week: Annotated[int | None, Form(ge=1, le=SEMESTER_WEEKS)] = None,
    due_at: Annotated[datetime | None, Form()] = None,
) -> Material:
    """Save the file, answer right away (202 = accepted), and process it in the background.
    A book is open to students as soon as it is processed; a lecture, lab or assignment
    stays hidden. A lab / assignment file also becomes graded work (see core/work.py);
    `due_at` (optional) is that work's deadline."""
    course = get_managed_course(db, course_id, user)
    if due_at is not None and due_at.tzinfo is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail="due_needs_timezone")
    staged = stage_upload(file)
    try:
        duplicate = db.scalar(
            select(Material.id).where(
                Material.course_id == course.id, Material.content_hash == staged.sha256
            )
        )
        if duplicate is not None:
            raise HTTPException(status.HTTP_409_CONFLICT, detail="duplicate_material")
        # Only a checked file goes to storage (disk or bucket).
        get_storage().put(staged.stored_name, staged.path, staged.content_type)
    except BaseException:
        staged.discard()
        raise

    material = Material(
        course_id=course.id,
        uploaded_by_id=user.id,
        filename=staged.filename,
        kind=kind,
        week=None if kind == MaterialKind.book else week,
        published_at=datetime.now(UTC) if kind == MaterialKind.book else None,
        stored_name=staged.stored_name,
        file_type=staged.file_type,
        size_bytes=staged.size,
        content_hash=staged.sha256,
        status=MaterialStatus.processing,
    )
    db.add(material)
    # a lab / assignment file becomes graded work at once
    sync_work(db, material, user.id, due_at=due_at)
    db.commit()
    db.refresh(material)
    background.add_task(process_material, material.id)
    return material


@router.get("/{material_id}", response_model=MaterialOut)
def get_material(course_id: int, material_id: int, user: CurrentUser, db: DbSession) -> Material:
    course = get_visible_course(db, course_id, user)
    return _get_material(db, course, material_id, user)


@router.patch("/{material_id}", response_model=MaterialOut)
def update_material(
    course_id: int, material_id: int, data: MaterialUpdate, user: CurrentUser, db: DbSession
) -> Material:
    """Change the kind and / or semester week. Turning a file into a book opens it."""
    course = get_managed_course(db, course_id, user)
    material = _get_material(db, course, material_id, user)
    changes = data.model_dump(exclude_unset=True)
    if changes.get("kind") is not None:
        material.kind = changes["kind"]
    if "week" in changes:
        material.week = changes["week"]
    if material.kind == MaterialKind.book:
        material.week = None
        now = datetime.now(UTC)
        if material.published_at is None or material.published_at > now:
            material.published_at = now
    sync_work(db, material, user.id)
    db.commit()
    db.refresh(material)
    return material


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
            media_type=FILE_TYPES[material.file_type][1],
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
    release_work(db, material)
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
