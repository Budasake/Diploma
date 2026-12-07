"""
Course calendar events the teacher adds: classes, labs, exams, deadlines.

The calendar page also shows two things that are not stored here: when a material
unlocks (`Material.published_at`) and, for students, which days have flashcard
reviews due (`FlashcardReview.next_review_at`).
"""

from datetime import datetime
from enum import StrEnum

from sqlalchemy import DateTime, Enum, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class EventKind(StrEnum):
    lesson = "lesson"  # a lecture or seminar
    lab = "lab"
    exam = "exam"
    deadline = "deadline"  # e.g. "Lab 2 report due"
    other = "other"


class CourseEvent(Base):
    __tablename__ = "course_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(200))
    kind: Mapped[EventKind] = mapped_column(
        Enum(EventKind, name="event_kind", values_callable=lambda e: [m.value for m in e]),
        default=EventKind.other,
    )
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    description: Mapped[str | None] = mapped_column(Text)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
