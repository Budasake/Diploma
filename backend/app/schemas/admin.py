"""Shapes of analytics and admin data (M6)."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.models import UserRole
from app.schemas.organization import OrganizationBrief


class RouteSummary(BaseModel):
    total: int  # questions answered in the window
    by_route: dict[str, int]
    avg_latency_ms: dict[str, int]
    llm_calls: int
    without_llm: int  # rule + precomputed + faq + cache + not_found
    llm_share: int | None  # % of questions that needed the LLM
    prompt_tokens: int
    output_tokens: int


class DayCount(BaseModel):
    date: str  # YYYY-MM-DD, Ulaanbaatar time
    total: int
    llm: int


class TopQuestion(BaseModel):
    question: str
    count: int
    routes: dict[str, int]


class GapQuestion(BaseModel):
    question: str
    count: int
    last_asked: datetime


class FaqHit(BaseModel):
    faq_item_id: int
    question: str
    count: int


class DraftUsage(BaseModel):
    jobs: int
    prompt_tokens: int
    output_tokens: int


class CourseAnalytics(BaseModel):
    days: int
    students_only: bool
    summary: RouteSummary
    per_day: list[DayCount]
    top_questions: list[TopQuestion]
    not_found: list[GapQuestion]
    faq_hits: list[FaqHit]
    drafts: DraftUsage


# ---------- admin: users ----------


class AdminUserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str
    role: UserRole
    is_active: bool
    organization: OrganizationBrief | None
    created_at: datetime


class AdminUserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=120)
    role: UserRole
    password: str = Field(min_length=8, max_length=128)
    organization_id: int | None = None

    @field_validator("email")
    @classmethod
    def lowercase_email(cls, value: str) -> str:
        return value.lower()

    @field_validator("full_name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        return value.strip()


class AdminUserUpdate(BaseModel):
    role: UserRole | None = None
    is_active: bool | None = None
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    organization_id: int | None = None  # send null to clear it


# ---------- admin: AI usage ----------


class CourseUsage(BaseModel):
    course_id: int
    title: str
    teacher_name: str
    questions: int
    llm_calls: int
    llm_share: int | None
    tokens: int  # chat + drafts, prompt + output
    draft_jobs: int


class TodayUsage(BaseModel):
    llm_calls: int
    limit: int  # 0 = no limit


class UserCounts(BaseModel):
    student: int
    teacher: int
    admin: int
    inactive: int


class UsageOut(BaseModel):
    days: int
    summary: RouteSummary
    per_day: list[DayCount]
    courses: list[CourseUsage]
    drafts: DraftUsage
    today: TodayUsage
    users: UserCounts


# ---------- admin: settings ----------


class SettingsOut(BaseModel):
    daily_llm_limit: int
    registration_open: bool


class SettingsUpdate(BaseModel):
    daily_llm_limit: int | None = None
    registration_open: bool | None = None
