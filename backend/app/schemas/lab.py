"""Shapes of lab-work data: assignments (teacher), submissions (student), reviews."""

from datetime import datetime
from typing import Literal

from pydantic import AwareDatetime, BaseModel, Field, field_validator, model_validator

from app.models import SEMESTER_WEEKS, SubmissionStatus, WorkKind


def _strip(value):
    if isinstance(value, str):
        value = value.strip()
        return value or None
    return value


class LabCreate(BaseModel):
    kind: WorkKind = WorkKind.lab
    title: str = Field(min_length=1, max_length=200)
    instructions: str | None = Field(default=None, max_length=10000)
    material_id: int | None = None  # a lab instructions file of this course
    week: int | None = Field(default=None, ge=1, le=SEMESTER_WEEKS)
    max_score: int = Field(default=10, ge=1, le=100)
    opens_at: AwareDatetime | None = None  # None = open now
    due_at: AwareDatetime | None = None  # None = no deadline
    allow_late: bool = True

    _strip = field_validator("title", "instructions", mode="before")(_strip)

    @model_validator(mode="after")
    def due_after_open(self):
        if self.opens_at is not None and self.due_at is not None and self.due_at <= self.opens_at:
            raise ValueError("due_before_open")
        return self


class LabUpdate(BaseModel):
    """Only the fields sent change. `due_at: null` removes the deadline; `opens_at: null`
    makes work that has a task file open together with that file."""

    title: str | None = Field(default=None, min_length=1, max_length=200)
    instructions: str | None = Field(default=None, max_length=10000)
    material_id: int | None = None
    week: int | None = Field(default=None, ge=1, le=SEMESTER_WEEKS)
    max_score: int | None = Field(default=None, ge=1, le=100)
    opens_at: AwareDatetime | None = None
    due_at: AwareDatetime | None = None
    allow_late: bool | None = None

    _strip = field_validator("title", "instructions", mode="before")(_strip)


class SubmissionCounts(BaseModel):
    students: int  # enrolled
    submitted: int  # handed in (any status)
    late: int
    ai_reviewed: int  # waiting for the teacher (AI review ready, or AI failed → grade by hand)
    returned: int  # graded and returned


class SubmissionFile(BaseModel):
    id: int
    filename: str
    file_type: str  # extension: pdf, docx, py, cpp …
    size_bytes: int


class MySubmission(BaseModel):
    """What a student sees about their own hand-in. No AI review, and the grade only
    once the teacher has returned it."""

    id: int
    files: list[SubmissionFile]
    note: str | None
    submitted_at: datetime
    is_late: bool
    attempt: int
    status: Literal["submitted", "returned"]
    score: float | None = None
    feedback: str | None = None
    returned_at: datetime | None = None


class LabOut(BaseModel):
    id: int
    course_id: int
    kind: WorkKind
    title: str
    instructions: str | None
    material_id: int | None
    material_filename: str | None
    week: int | None
    max_score: int
    opens_at: datetime | None  # None = its file is not published yet
    opens_with_file: bool  # opens when its task file is published (no own open time)
    due_at: datetime | None  # None = no deadline
    allow_late: bool
    is_open: bool  # students can see it
    is_past_due: bool
    created_at: datetime
    counts: SubmissionCounts | None = None  # teacher only
    my_submission: MySubmission | None = None  # student only


class AiReview(BaseModel):
    """The AI's check of one submission — shown to the teacher only."""

    score: float
    summary: str
    meets_requirements: bool
    strengths: list[str]
    issues: list[str]
    suggestions: list[str]


class TeacherSubmission(BaseModel):
    id: int
    student_id: int
    student_name: str
    student_email: str
    files: list[SubmissionFile]
    note: str | None
    submitted_at: datetime
    is_late: bool
    attempt: int
    status: SubmissionStatus
    ai_review: AiReview | None
    ai_error: str | None
    ai_model: str | None
    ai_reviewed_at: datetime | None
    score: float | None
    feedback: str | None
    returned_at: datetime | None


class RosterRow(BaseModel):
    student_id: int
    student_name: str
    student_email: str
    submission: TeacherSubmission | None


class LabSubmissionsOut(BaseModel):
    lab: LabOut
    rows: list[RosterRow]  # every enrolled student, handed in or not


class GradeRequest(BaseModel):
    score: float = Field(ge=0)
    feedback: str | None = Field(default=None, max_length=10000)
    # True = the student sees the grade now; False = save it as a draft.
    return_to_student: bool = True

    _strip = field_validator("feedback", mode="before")(_strip)
