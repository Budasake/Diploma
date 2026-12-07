"""Shapes of AI draft data (M4) sent to and from the API."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models import JobStatus, ReviewStatus


def _strip(value):
    return value.strip() if isinstance(value, str) else value


class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    material_id: int
    status: JobStatus
    error: str | None
    llm_model: str | None
    prompt_tokens: int | None
    output_tokens: int | None
    pages_used: int | None
    stats: dict | None  # added / skipped-as-duplicate counts, see ai/drafts.py
    created_at: datetime
    finished_at: datetime | None


class _ReviewedOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    material_id: int
    review_status: ReviewStatus
    reviewed_at: datetime | None
    updated_at: datetime


class SummaryOut(_ReviewedOut):
    content: str


class GlossaryOut(_ReviewedOut):
    term: str
    definition: str
    page: int | None


class QuizOut(_ReviewedOut):
    question: str
    options: list[str]
    correct_index: int
    explanation: str | None
    page: int | None


class DraftsOut(BaseModel):
    jobs: list[JobOut]  # newest job per material
    summaries: list[SummaryOut]
    glossary: list[GlossaryOut]
    quiz: list[QuizOut]


class SummaryUpdate(BaseModel):
    content: str | None = Field(default=None, min_length=1, max_length=10000)
    review_status: ReviewStatus | None = None

    @field_validator("content", mode="before")
    @classmethod
    def strip(cls, value):
        return _strip(value)


class GlossaryUpdate(BaseModel):
    term: str | None = Field(default=None, min_length=1, max_length=200)
    definition: str | None = Field(default=None, min_length=1, max_length=3000)
    page: int | None = Field(default=None, ge=1)
    clear_page: bool = False  # page=None can't say "remove the page", this can
    review_status: ReviewStatus | None = None

    @field_validator("term", "definition", mode="before")
    @classmethod
    def strip(cls, value):
        return _strip(value)


class QuizUpdate(BaseModel):
    question: str | None = Field(default=None, min_length=1, max_length=2000)
    options: list[str] | None = Field(default=None, min_length=4, max_length=4)
    correct_index: int | None = Field(default=None, ge=0, le=3)
    explanation: str | None = Field(default=None, max_length=3000)
    page: int | None = Field(default=None, ge=1)
    clear_page: bool = False
    review_status: ReviewStatus | None = None

    @field_validator("question", "explanation", mode="before")
    @classmethod
    def strip(cls, value):
        return _strip(value)

    @field_validator("options")
    @classmethod
    def options_filled(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return value
        value = [o.strip() for o in value]
        if not all(value) or len({o.casefold() for o in value}) != 4:
            raise ValueError("4 different, non-empty options are needed")
        return value


class ApproveAllResult(BaseModel):
    summaries: int
    glossary: int
    quiz: int


# ---------- what students see (approved only) ----------


class StudySummary(BaseModel):
    material_id: int
    filename: str
    topic_id: int | None
    content: str


class StudyTerm(BaseModel):
    id: int
    material_id: int
    filename: str
    topic_id: int | None
    term: str
    definition: str
    page: int | None


class StudyOut(BaseModel):
    summaries: list[StudySummary]
    glossary: list[StudyTerm]
    quiz_count: int  # approved questions (quizzes themselves come in M5)
