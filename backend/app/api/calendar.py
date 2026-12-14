"""
Calendar: one view of everything dated in the user's courses.

- Teacher events (classes, labs, exams, deadlines): the course's teacher adds,
  changes and deletes them; everyone in the course sees them.
- Material unlocks: when a material becomes visible to students (its
  `published_at`). Teachers see every scheduled file; students only ready ones.
- Lab deadlines (from Лаборатори): students see open labs, with "handed in" or not.
- Flashcard reviews (students only): how many cards are due on each day.

Nothing here calls the LLM.
"""

from collections import Counter
from datetime import UTC, datetime, time, timedelta
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Response, status
from pydantic import AwareDatetime
from sqlalchemy import func, or_, select

from app.api.courses import can_manage, get_managed_course, my_courses_query
from app.api.deps import CurrentUser, DbSession
from app.core.system_settings import LOCAL_TZ
from app.learning.flashcards import approved_terms_query
from app.models import (
    CourseEvent,
    FlashcardReview,
    GlossaryTerm,
    LabAssignment,
    LabSubmission,
    Material,
    MaterialKind,
    MaterialStatus,
)
from app.schemas.calendar import (
    CalendarCourse,
    CalendarItem,
    CalendarOut,
    EventCreate,
    EventOut,
    EventUpdate,
)

router = APIRouter(tags=["calendar"])

MAX_RANGE = timedelta(days=100)  # a month view with its leading/trailing weeks fits easily


# ---------- teacher events ----------


def _get_event(db: DbSession, course_id: int, event_id: int) -> CourseEvent:
    event = db.get(CourseEvent, event_id)
    if event is None or event.course_id != course_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="event_not_found")
    return event


@router.post(
    "/courses/{course_id}/events", response_model=EventOut, status_code=status.HTTP_201_CREATED
)
def create_event(
    course_id: int, data: EventCreate, user: CurrentUser, db: DbSession
) -> CourseEvent:
    course = get_managed_course(db, course_id, user)
    event = CourseEvent(**data.model_dump(), course_id=course.id, created_by_id=user.id)
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


@router.patch("/courses/{course_id}/events/{event_id}", response_model=EventOut)
def update_event(
    course_id: int, event_id: int, data: EventUpdate, user: CurrentUser, db: DbSession
) -> CourseEvent:
    course = get_managed_course(db, course_id, user)
    event = _get_event(db, course.id, event_id)
    changes = data.model_dump(exclude_unset=True)
    for field in ("title", "kind", "starts_at"):  # these can't be cleared
        if field in changes and changes[field] is None:
            del changes[field]
    for field, value in changes.items():
        setattr(event, field, value)
    if event.ends_at is not None and event.ends_at < event.starts_at:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail="ends_before_start")
    db.commit()
    db.refresh(event)
    return event


@router.delete("/courses/{course_id}/events/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_event(course_id: int, event_id: int, user: CurrentUser, db: DbSession) -> Response:
    course = get_managed_course(db, course_id, user)
    db.delete(_get_event(db, course.id, event_id))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------- the merged calendar ----------


def _local_day_start(moment: datetime) -> datetime:
    return datetime.combine(moment.astimezone(LOCAL_TZ).date(), time.min, tzinfo=LOCAL_TZ)


@router.get("/calendar", response_model=CalendarOut)
def calendar(
    user: CurrentUser,
    db: DbSession,
    start: Annotated[AwareDatetime, Query()],
    end: Annotated[AwareDatetime, Query()],
    course_id: int | None = None,
) -> CalendarOut:
    """Everything between `start` and `end` in the user's courses (or one course)."""
    if end <= start or end - start > MAX_RANGE:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail="invalid_range")
    courses = list(db.scalars(my_courses_query(user)))
    if course_id is not None:
        courses = [c for c in courses if c.id == course_id]
        if not courses:
            raise HTTPException(status.HTTP_404_NOT_FOUND, detail="course_not_found")
    by_id = {c.id: c for c in courses}
    managed = {c.id for c in courses if can_manage(user, c)}
    now = datetime.now(UTC)
    items: list[CalendarItem] = []

    # Teacher events that overlap the range.
    for e in db.scalars(
        select(CourseEvent).where(
            CourseEvent.course_id.in_(by_id),
            CourseEvent.starts_at < end,
            func.coalesce(CourseEvent.ends_at, CourseEvent.starts_at) >= start,
        )
    ):
        items.append(
            CalendarItem(
                type="event",
                key=f"event-{e.id}",
                title=e.title,
                starts_at=e.starts_at,
                ends_at=e.ends_at,
                course_id=e.course_id,
                course_title=by_id[e.course_id].title,
                kind=e.kind,
                description=e.description,
                event_id=e.id,
            )
        )

    # Material unlocks (lectures, labs). Students see only ready files.
    for m in db.scalars(
        select(Material).where(
            Material.course_id.in_(by_id),
            Material.published_at >= start,
            Material.published_at < end,
            Material.kind != MaterialKind.book,  # books are always open — no unlock date
            or_(Material.course_id.in_(managed), Material.status == MaterialStatus.ready),
        )
    ):
        items.append(
            CalendarItem(
                type="unlock",
                key=f"unlock-{m.id}",
                title=m.filename,
                starts_at=m.published_at,
                course_id=m.course_id,
                course_title=by_id[m.course_id].title,
                material_id=m.id,
                unlocked=m.is_visible(now),
            )
        )

    # Lab / assignment deadlines. Students only see work that is already open.
    lab_query = (
        select(LabAssignment)
        .outerjoin(Material, LabAssignment.material_id == Material.id)
        .where(
            LabAssignment.course_id.in_(by_id),
            LabAssignment.due_at >= start,  # work without a deadline is left out
            LabAssignment.due_at < end,
            or_(LabAssignment.course_id.in_(managed), LabAssignment.open_filter(now)),
        )
    )
    labs = list(db.scalars(lab_query))
    handed_in = set(
        db.scalars(
            select(LabSubmission.assignment_id).where(
                LabSubmission.student_id == user.id,
                LabSubmission.assignment_id.in_([lab.id for lab in labs]),
            )
        )
    )
    for lab in labs:
        items.append(
            CalendarItem(
                type="lab",
                key=f"lab-{lab.id}",
                title=lab.title,
                starts_at=lab.due_at,
                course_id=lab.course_id,
                course_title=by_id[lab.course_id].title,
                lab_id=lab.id,
                lab_kind=lab.kind.value,
                submitted=None if lab.course_id in managed else lab.id in handed_in,
            )
        )

    # Flashcards due per day (students). Overdue cards count for today.
    for course in courses:
        if course.id in managed:
            continue
        due_dates = db.scalars(
            select(FlashcardReview.next_review_at).where(
                FlashcardReview.student_id == user.id,
                FlashcardReview.term_id.in_(
                    approved_terms_query(course.id).with_only_columns(GlossaryTerm.id)
                ),
            )
        )
        per_day = Counter(_local_day_start(max(d, now)) for d in due_dates)
        for day, count in sorted(per_day.items()):
            if start <= day + timedelta(days=1) and day < end:
                items.append(
                    CalendarItem(
                        type="review",
                        key=f"review-{course.id}-{day.date().isoformat()}",
                        title="Карт давтах",
                        starts_at=day,
                        course_id=course.id,
                        course_title=course.title,
                        count=count,
                    )
                )

    items.sort(key=lambda i: (i.starts_at, i.type, i.title))
    return CalendarOut(
        courses=[
            CalendarCourse(id=c.id, title=c.title, can_manage=c.id in managed) for c in courses
        ],
        items=items,
    )
