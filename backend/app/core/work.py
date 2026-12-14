"""
Graded work made from uploaded files.

When the teacher uploads a file of kind "lab" or "assignment", a work item
(LabAssignment) is made from it at once — title from the file name, the file's
week, the deadline given on upload (or none), and it opens to students together
with the file. The deadline and points can be changed later in the Лаборатори /
Бие даалт tab. Call `sync_work()` after every change to a material's kind or week,
and `release_work()` before deleting a material.
"""

import re
from datetime import UTC, datetime

from sqlalchemy import exists, select
from sqlalchemy.orm import Session

from app.models import LabAssignment, LabSubmission, Material, MaterialKind, WorkKind

WORK_KINDS = {MaterialKind.lab: WorkKind.lab, MaterialKind.assignment: WorkKind.assignment}


def title_from_filename(filename: str) -> str:
    """«Лаб_ажил_1.pdf» → «Лаб ажил 1»."""
    name = re.sub(r"\.(pdf|docx)$", "", filename, flags=re.IGNORECASE)
    name = re.sub(r"[_\s]+", " ", name).strip()
    return (name or filename)[:200]


def _has_submissions(db: Session, work: LabAssignment) -> bool:
    return bool(db.scalar(select(exists().where(LabSubmission.assignment_id == work.id))))


def _linked(db: Session, material: Material) -> list[LabAssignment]:
    return list(db.scalars(select(LabAssignment).where(LabAssignment.material_id == material.id)))


def sync_work(
    db: Session,
    material: Material,
    user_id: int | None = None,
    due_at: datetime | None = None,
) -> None:
    """Make, update or remove the work item of this file (the caller commits).
    `due_at` is the deadline for a newly made work item (set on upload)."""
    db.flush()  # the material needs its id
    works = _linked(db, material)
    kind = WORK_KINDS.get(material.kind)
    if kind is None:
        # No longer a lab / assignment file: drop work nobody handed in yet.
        for work in works:
            if not _has_submissions(db, work):
                db.delete(work)
        return
    if not works:
        db.add(
            LabAssignment(
                course_id=material.course_id,
                material_id=material.id,
                kind=kind,
                title=title_from_filename(material.filename),
                week=material.week,
                opens_at=None,  # opens with the file
                due_at=due_at,  # None = no deadline (the teacher may add one later)
                created_by_id=user_id,
            )
        )
        return
    for work in works:
        work.kind = kind
        work.week = material.week


def release_work(db: Session, material: Material) -> None:
    """Before a file is deleted: drop its work items, but keep ones with hand-ins
    (they keep the open time the file had, so students still see their grade)."""
    for work in _linked(db, material):
        if not _has_submissions(db, work):
            db.delete(work)
        elif work.opens_at is None:
            work.opens_at = material.published_at or datetime.now(UTC)
