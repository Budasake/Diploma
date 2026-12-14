"""Shapes of course-material data sent by the API."""

from datetime import datetime

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from app.models import SEMESTER_WEEKS, MaterialKind, MaterialStatus


class MaterialOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    course_id: int
    topic_id: int | None
    kind: MaterialKind
    week: int | None
    filename: str
    file_type: str
    size_bytes: int
    status: MaterialStatus
    error: str | None
    page_count: int | None
    chunk_count: int
    ocr_pages: list[int] | None = None  # pages read from images (OCR)
    created_at: datetime
    processed_at: datetime | None
    published_at: datetime | None  # None = hidden; in the future = scheduled
    visible_now: bool  # students can open it right now


class PublishRequest(BaseModel):
    material_ids: list[int] = Field(min_length=1, max_length=200)
    # now → publish, a later time → schedule, null → hide. Must carry a time zone.
    published_at: AwareDatetime | None


class PublishByWeekRequest(BaseModel):
    """Schedule each lecture / lab to open at the start of its semester week."""

    material_ids: list[int] = Field(min_length=1, max_length=200)


class MaterialUpdate(BaseModel):
    kind: MaterialKind | None = None
    week: int | None = Field(default=None, ge=1, le=SEMESTER_WEEKS)  # null clears it


class ChunkOut(BaseModel):
    """One piece of text the AI can search (see app/ingest/chunking.py)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    position: int
    page: int | None
    text: str
