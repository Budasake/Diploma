"""Shapes of course-material data sent by the API."""

from datetime import datetime

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from app.models import MaterialStatus


class MaterialOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    course_id: int
    topic_id: int | None
    filename: str
    file_type: str
    size_bytes: int
    status: MaterialStatus
    error: str | None
    page_count: int | None
    chunk_count: int
    created_at: datetime
    processed_at: datetime | None
    published_at: datetime | None  # None = hidden; in the future = scheduled
    visible_now: bool  # students can open it right now


class PublishRequest(BaseModel):
    material_ids: list[int] = Field(min_length=1, max_length=200)
    # now → publish, a later time → schedule, null → hide. Must carry a time zone.
    published_at: AwareDatetime | None


class ChunkOut(BaseModel):
    """One piece of text the AI can search (see app/ingest/chunking.py)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    position: int
    page: int | None
    text: str
