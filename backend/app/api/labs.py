"""
Graded work — Лаборатори (kind=lab) and Бие даалт (kind=assignment): student hand-ins,
AI review, grades. Work is made automatically when the teacher uploads a lab /
assignment file (core/work.py); the deadline and points are optional extras.

Who can do what:
- Teacher of the course (or admin): create / change / delete labs, see every
  student's hand-in with the AI review, re-run the AI, grade and return.
- Enrolled student: see work that is open (its own opens_at, or its file is
  published), hand in 1–3 files (PDF / DOCX report and / or source-code files) and a
  note — again until the teacher returns a grade — and see the
  teacher's grade and feedback once returned. Never the AI review.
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
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai.lab_review import review_submission
from app.api.courses import can_manage, get_managed_course, get_visible_course
from app.api.deps import CurrentUser, DbSession
from app.core.storage import get_storage
from app.core.uploads import content_type_for, is_code, stage_upload
from app.models import (
    MAX_SUBMISSION_FILES,
    Course,
    Enrollment,
    LabAssignment,
    LabSubmission,
    LabSubmissionFile,
    Material,
    SubmissionStatus,
    User,
    UserRole,
    WorkKind,
)
from app.schemas.lab import (
    AiReview,
    GradeRequest,
    LabCreate,
    LabOut,
    LabSubmissionsOut,
    LabUpdate,
    MySubmission,
    RosterRow,
    SubmissionCounts,
    SubmissionFile,
    TeacherSubmission,
)

router = APIRouter(prefix="/courses/{course_id}/labs", tags=["labs"])

MAX_NOTE = 2000


# ---------- helpers ----------


def _now() -> datetime:
    return datetime.now(UTC)


def _get_lab(db: Session, course: Course, lab_id: int, user: User) -> LabAssignment:
    lab = db.get(LabAssignment, lab_id)
    if lab is None or lab.course_id != course.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="lab_not_found")
    if not can_manage(user, course) and not lab.is_open(_now()):
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="lab_not_found")
    return lab


def _check_material(db: Session, course: Course, material_id: int | None) -> None:
    if material_id is None:
        return
    material = db.get(Material, material_id)
    if material is None or material.course_id != course.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="material_not_found")


def _counts(db: Session, course: Course, lab_ids: list[int]) -> dict[int, SubmissionCounts]:
    students = (
        db.scalar(select(func.count(Enrollment.id)).where(Enrollment.course_id == course.id)) or 0
    )
    rows = db.execute(
        select(
            LabSubmission.assignment_id,
            func.count(LabSubmission.id),
            func.count(LabSubmission.id).filter(LabSubmission.is_late),
            # waiting for the teacher: with an AI review, or the AI failed (grade by hand)
            func.count(LabSubmission.id).filter(
                LabSubmission.status.in_([SubmissionStatus.ai_reviewed, SubmissionStatus.ai_failed])
            ),
            func.count(LabSubmission.id).filter(LabSubmission.status == SubmissionStatus.returned),
        )
        .where(LabSubmission.assignment_id.in_(lab_ids))
        .group_by(LabSubmission.assignment_id)
    ).all()
    by_lab = {r[0]: r[1:] for r in rows}
    return {
        lab_id: SubmissionCounts(
            students=students,
            submitted=by_lab.get(lab_id, (0, 0, 0, 0))[0],
            late=by_lab.get(lab_id, (0, 0, 0, 0))[1],
            ai_reviewed=by_lab.get(lab_id, (0, 0, 0, 0))[2],
            returned=by_lab.get(lab_id, (0, 0, 0, 0))[3],
        )
        for lab_id in lab_ids
    }


def _files(sub: LabSubmission) -> list[SubmissionFile]:
    return [
        SubmissionFile(id=f.id, filename=f.filename, file_type=f.file_type, size_bytes=f.size_bytes)
        for f in sub.files
    ]


def _my_submission(sub: LabSubmission | None) -> MySubmission | None:
    if sub is None:
        return None
    returned = sub.status == SubmissionStatus.returned
    return MySubmission(
        id=sub.id,
        files=_files(sub),
        note=sub.note,
        submitted_at=sub.submitted_at,
        is_late=sub.is_late,
        attempt=sub.attempt,
        status="returned" if returned else "submitted",
        score=sub.score if returned else None,
        feedback=sub.feedback if returned else None,
        returned_at=sub.returned_at if returned else None,
    )


def _lab_out(
    lab: LabAssignment,
    now: datetime,
    counts: SubmissionCounts | None = None,
    mine: LabSubmission | None = None,
) -> LabOut:
    return LabOut(
        id=lab.id,
        course_id=lab.course_id,
        kind=lab.kind,
        title=lab.title,
        instructions=lab.instructions,
        material_id=lab.material_id,
        material_filename=lab.material.filename if lab.material else None,
        week=lab.week,
        max_score=lab.max_score,
        opens_at=lab.open_at(),
        opens_with_file=lab.opens_at is None,
        due_at=lab.due_at,
        allow_late=lab.allow_late,
        is_open=lab.is_open(now),
        is_past_due=lab.due_at is not None and lab.due_at < now,
        created_at=lab.created_at,
        counts=counts,
        my_submission=_my_submission(mine),
    )


def _teacher_submission(sub: LabSubmission) -> TeacherSubmission:
    return TeacherSubmission(
        id=sub.id,
        student_id=sub.student_id,
        student_name=sub.student.full_name,
        student_email=sub.student.email,
        files=_files(sub),
        note=sub.note,
        submitted_at=sub.submitted_at,
        is_late=sub.is_late,
        attempt=sub.attempt,
        status=sub.status,
        ai_review=AiReview.model_validate(sub.ai_review) if sub.ai_review else None,
        ai_error=sub.ai_error,
        ai_model=sub.ai_model,
        ai_reviewed_at=sub.ai_reviewed_at,
        score=sub.score,
        feedback=sub.feedback,
        returned_at=sub.returned_at,
    )


def _get_submission(db: Session, lab: LabAssignment, submission_id: int) -> LabSubmission:
    sub = db.get(LabSubmission, submission_id)
    if sub is None or sub.assignment_id != lab.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="submission_not_found")
    return sub


# ---------- labs ----------


ORDER = (
    LabAssignment.week.asc().nulls_last(),
    LabAssignment.due_at.asc().nulls_last(),
    LabAssignment.title,
    LabAssignment.id,
)


@router.get("", response_model=list[LabOut])
def list_labs(
    course_id: int,
    user: CurrentUser,
    db: DbSession,
    kind: Annotated[WorkKind | None, Query()] = None,
) -> list[LabOut]:
    """Labs and / or assignments, week by week (`?kind=lab|assignment`)."""
    course = get_visible_course(db, course_id, user)
    now = _now()
    query = select(LabAssignment).where(LabAssignment.course_id == course.id)
    if kind is not None:
        query = query.where(LabAssignment.kind == kind)
    if can_manage(user, course):
        labs = list(db.scalars(query.order_by(*ORDER)))
        counts = _counts(db, course, [lab.id for lab in labs])
        return [_lab_out(lab, now, counts=counts[lab.id]) for lab in labs]
    labs = list(
        db.scalars(
            query.outerjoin(Material, LabAssignment.material_id == Material.id)
            .where(LabAssignment.open_filter(now))
            .order_by(*ORDER)
        )
    )
    mine = {
        s.assignment_id: s
        for s in db.scalars(
            select(LabSubmission).where(
                LabSubmission.student_id == user.id,
                LabSubmission.assignment_id.in_([lab.id for lab in labs]),
            )
        )
    }
    return [_lab_out(lab, now, mine=mine.get(lab.id)) for lab in labs]


@router.post("", response_model=LabOut, status_code=status.HTTP_201_CREATED)
def create_lab(course_id: int, data: LabCreate, user: CurrentUser, db: DbSession) -> LabOut:
    course = get_managed_course(db, course_id, user)
    _check_material(db, course, data.material_id)
    values = data.model_dump()
    values["opens_at"] = values["opens_at"] or _now()
    if values["due_at"] is not None and values["due_at"] <= values["opens_at"]:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail="due_before_open")
    lab = LabAssignment(**values, course_id=course.id, created_by_id=user.id)
    db.add(lab)
    db.commit()
    db.refresh(lab)
    return _lab_out(lab, _now(), counts=_counts(db, course, [lab.id])[lab.id])


@router.get("/{lab_id}", response_model=LabOut)
def get_lab(course_id: int, lab_id: int, user: CurrentUser, db: DbSession) -> LabOut:
    course = get_visible_course(db, course_id, user)
    lab = _get_lab(db, course, lab_id, user)
    if can_manage(user, course):
        return _lab_out(lab, _now(), counts=_counts(db, course, [lab.id])[lab.id])
    mine = db.scalar(
        select(LabSubmission).where(
            LabSubmission.assignment_id == lab.id, LabSubmission.student_id == user.id
        )
    )
    return _lab_out(lab, _now(), mine=mine)


@router.patch("/{lab_id}", response_model=LabOut)
def update_lab(
    course_id: int, lab_id: int, data: LabUpdate, user: CurrentUser, db: DbSession
) -> LabOut:
    course = get_managed_course(db, course_id, user)
    lab = _get_lab(db, course, lab_id, user)
    changes = data.model_dump(exclude_unset=True)
    for field in ("title", "max_score", "allow_late"):
        if field in changes and changes[field] is None:
            del changes[field]  # can't be cleared
    if "material_id" in changes:
        _check_material(db, course, changes["material_id"])
    for field, value in changes.items():
        setattr(lab, field, value)
    if lab.opens_at is None and lab.material_id is None:
        lab.opens_at = _now()  # nothing to open together with
    db.flush()
    db.refresh(lab)  # load the (new) task file for open_at()
    open_at = lab.open_at()
    if lab.due_at is not None and open_at is not None and lab.due_at <= open_at:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail="due_before_open")
    db.commit()
    db.refresh(lab)
    return _lab_out(lab, _now(), counts=_counts(db, course, [lab.id])[lab.id])


@router.delete("/{lab_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_lab(course_id: int, lab_id: int, user: CurrentUser, db: DbSession) -> Response:
    course = get_managed_course(db, course_id, user)
    lab = _get_lab(db, course, lab_id, user)
    keys = list(
        db.scalars(
            select(LabSubmissionFile.stored_name)
            .join(LabSubmission)
            .where(LabSubmission.assignment_id == lab.id)
        )
    )
    db.delete(lab)  # submissions go too (ON DELETE CASCADE)
    db.commit()
    storage = get_storage()
    for key in keys:
        storage.delete(key)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------- student: hand in ----------


@router.post("/{lab_id}/submission", response_model=MySubmission, status_code=202)
def submit_lab(
    course_id: int,
    lab_id: int,
    files: Annotated[list[UploadFile], File()],
    background: BackgroundTasks,
    user: CurrentUser,
    db: DbSession,
    note: Annotated[str | None, Form(max_length=MAX_NOTE)] = None,
) -> MySubmission:
    """Hand in (or replace) the lab work: 1–3 files (a PDF / DOCX report and / or source
    code). A new hand-in replaces all earlier files. The AI review starts in the background."""
    course = get_visible_course(db, course_id, user)
    if user.role != UserRole.student or can_manage(user, course):
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="students_only")
    lab = _get_lab(db, course, lab_id, user)
    now = _now()
    late = lab.due_at is not None and now > lab.due_at
    if late and not lab.allow_late:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="lab_closed")
    sub = db.scalar(
        select(LabSubmission).where(
            LabSubmission.assignment_id == lab.id, LabSubmission.student_id == user.id
        )
    )
    if sub is not None and sub.status == SubmissionStatus.returned:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="already_graded")

    files = [f for f in files if f.filename]
    if not files:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="no_files")
    if len(files) > MAX_SUBMISSION_FILES:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="too_many_files")

    storage = get_storage()
    staged, saved = [], []
    try:
        for upload in files:
            staged.append(stage_upload(upload, prefix="lab-", allow_code=True))
        for item in staged:
            storage.put(item.stored_name, item.path, item.content_type)
            saved.append(item.stored_name)
    except BaseException:
        for key in saved:  # don't leave half a hand-in in storage
            storage.delete(key)
        raise
    finally:
        for item in staged:
            item.discard()

    old_keys = [f.stored_name for f in sub.files] if sub is not None else []
    if sub is None:
        sub = LabSubmission(assignment_id=lab.id, student_id=user.id, attempt=0)
        db.add(sub)
    sub.files = [
        LabSubmissionFile(
            position=n,
            filename=item.filename,
            stored_name=item.stored_name,
            file_type=item.file_type,
            size_bytes=item.size,
        )
        for n, item in enumerate(staged)
    ]
    sub.note = (note or "").strip() or None
    sub.submitted_at = now
    sub.is_late = late
    sub.attempt = (sub.attempt or 0) + 1
    sub.status = SubmissionStatus.submitted
    for field in ("ai_score", "ai_review", "ai_error", "ai_model", "ai_reviewed_at"):
        setattr(sub, field, None)
    sub.ai_prompt_tokens = sub.ai_output_tokens = None
    sub.score = sub.feedback = None
    db.commit()
    db.refresh(sub)
    for key in old_keys:
        storage.delete(key)
    background.add_task(review_submission, sub.id)
    return _my_submission(sub)


# ---------- teacher: review and grade ----------


@router.get("/{lab_id}/submissions", response_model=LabSubmissionsOut)
def list_submissions(
    course_id: int, lab_id: int, user: CurrentUser, db: DbSession
) -> LabSubmissionsOut:
    course = get_managed_course(db, course_id, user)
    lab = _get_lab(db, course, lab_id, user)
    subs = {
        s.student_id: s
        for s in db.scalars(select(LabSubmission).where(LabSubmission.assignment_id == lab.id))
    }
    students = db.scalars(
        select(User)
        .join(Enrollment, Enrollment.student_id == User.id)
        .where(Enrollment.course_id == course.id)
        .order_by(User.full_name)
    ).all()
    rows = [
        RosterRow(
            student_id=s.id,
            student_name=s.full_name,
            student_email=s.email,
            submission=_teacher_submission(subs[s.id]) if s.id in subs else None,
        )
        for s in students
    ]
    # Hand-ins from students who have left the course stay visible to the teacher.
    rows += [
        RosterRow(
            student_id=sub.student_id,
            student_name=sub.student.full_name,
            student_email=sub.student.email,
            submission=_teacher_submission(sub),
        )
        for sid, sub in subs.items()
        if sid not in {s.id for s in students}
    ]
    return LabSubmissionsOut(
        lab=_lab_out(lab, _now(), counts=_counts(db, course, [lab.id])[lab.id]), rows=rows
    )


@router.get("/{lab_id}/submissions/{submission_id}/files/{file_id}")
def open_submission_file(
    course_id: int,
    lab_id: int,
    submission_id: int,
    file_id: int,
    user: CurrentUser,
    db: DbSession,
) -> Response:
    """One handed-in file: for the course's teacher, or the student who sent it.
    PDF and code / text open in the browser; DOCX downloads."""
    course = get_visible_course(db, course_id, user)
    lab = _get_lab(db, course, lab_id, user)
    sub = _get_submission(db, lab, submission_id)
    if not can_manage(user, course) and sub.student_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="submission_not_found")
    item = next((f for f in sub.files if f.id == file_id), None)
    if item is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="submission_not_found")
    try:
        response = get_storage().response(
            item.stored_name,
            media_type=content_type_for(item.file_type),
            filename=item.filename,
            inline=item.file_type == "pdf" or is_code(item.file_type),
        )
    except FileNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="submission_not_found") from None
    # A student's .html / .js is shown as plain text, never run by the browser.
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@router.post(
    "/{lab_id}/submissions/{submission_id}/review",
    response_model=TeacherSubmission,
    status_code=202,
)
def rerun_review(
    course_id: int,
    lab_id: int,
    submission_id: int,
    background: BackgroundTasks,
    user: CurrentUser,
    db: DbSession,
) -> TeacherSubmission:
    """Ask the AI again (e.g. after it failed or the daily limit has reset)."""
    course = get_managed_course(db, course_id, user)
    lab = _get_lab(db, course, lab_id, user)
    sub = _get_submission(db, lab, submission_id)
    if sub.status == SubmissionStatus.returned:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="already_graded")
    sub.status = SubmissionStatus.submitted
    sub.ai_error = None
    db.commit()
    db.refresh(sub)
    background.add_task(review_submission, sub.id)
    return _teacher_submission(sub)


@router.patch("/{lab_id}/submissions/{submission_id}", response_model=TeacherSubmission)
def grade_submission(
    course_id: int,
    lab_id: int,
    submission_id: int,
    data: GradeRequest,
    user: CurrentUser,
    db: DbSession,
) -> TeacherSubmission:
    """Save the teacher's score and feedback; `return_to_student` shows it to the student."""
    course = get_managed_course(db, course_id, user)
    lab = _get_lab(db, course, lab_id, user)
    sub = _get_submission(db, lab, submission_id)
    if data.score > lab.max_score:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail="score_too_high")
    sub.score = data.score
    sub.feedback = data.feedback
    sub.graded_by_id = user.id
    if data.return_to_student:
        sub.status = SubmissionStatus.returned
        sub.returned_at = _now()
    db.commit()
    db.refresh(sub)
    return _teacher_submission(sub)


@router.post("/{lab_id}/submissions/{submission_id}/reopen", response_model=TeacherSubmission)
def reopen_submission(
    course_id: int, lab_id: int, submission_id: int, user: CurrentUser, db: DbSession
) -> TeacherSubmission:
    """Take a returned grade back (the student may hand in again)."""
    course = get_managed_course(db, course_id, user)
    lab = _get_lab(db, course, lab_id, user)
    sub = _get_submission(db, lab, submission_id)
    if sub.status == SubmissionStatus.returned:
        sub.status = SubmissionStatus.ai_reviewed if sub.ai_review else SubmissionStatus.ai_failed
        sub.returned_at = None
        db.commit()
        db.refresh(sub)
    return _teacher_submission(sub)
