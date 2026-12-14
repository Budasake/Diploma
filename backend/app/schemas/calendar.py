"""Shapes of calendar data: teacher events and the merged calendar view."""

from datetime import datetime
from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models import EventKind


def _strip(value):
    return value.strip() if isinstance(value, str) else value


class EventCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    kind: EventKind = EventKind.other
    starts_at: AwareDatetime
    ends_at: AwareDatetime | None = None
    description: str | None = Field(default=None, max_length=2000)

    _strip_title = field_validator("title", "description", mode="before")(_strip)

    @model_validator(mode="after")
    def ends_after_start(self):
        if self.ends_at is not None and self.ends_at < self.starts_at:
            raise ValueError("ends_before_start")
        return self


class EventUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    kind: EventKind | None = None
    starts_at: AwareDatetime | None = None
    ends_at: AwareDatetime | None = None
    description: str | None = Field(default=None, max_length=2000)

    _strip_title = field_validator("title", "description", mode="before")(_strip)


class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    course_id: int
    title: str
    kind: EventKind
    starts_at: datetime
    ends_at: datetime | None
    description: str | None


class CalendarItem(BaseModel):
    """One thing on the calendar.

    - event:  something the teacher added (class, lab, exam, deadline)
    - unlock: a material becomes visible to students at `starts_at`
    - review: a student's flashcards due that day (`count` cards)
    - lab:    a lab / assignment deadline (`lab_id`, `lab_kind`; `submitted` = this
              student handed in)
    """

    type: Literal["event", "unlock", "review", "lab"]
    key: str  # unique on the page, e.g. "event-3"
    title: str
    starts_at: datetime
    ends_at: datetime | None = None
    course_id: int
    course_title: str
    kind: EventKind | None = None
    description: str | None = None
    event_id: int | None = None
    material_id: int | None = None
    unlocked: bool | None = None  # unlocks: already visible to students
    count: int | None = None
    lab_id: int | None = None
    lab_kind: Literal["lab", "assignment"] | None = None
    submitted: bool | None = None  # labs, students only


class CalendarCourse(BaseModel):
    id: int
    title: str
    can_manage: bool


class CalendarOut(BaseModel):
    courses: list[CalendarCourse]
    items: list[CalendarItem]
