"""Shapes of chat data sent to and from the API."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models import MessageRole, Route


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    conversation_id: int | None = None
    # Chat category: search only the course book, the lectures, or the labs.
    # None = every file (the teacher's test chat, older clients).
    scope: Literal["book", "lecture", "lab"] | None = None

    @field_validator("message")
    @classmethod
    def strip(cls, value: str) -> str:
        return value.strip()


class Citation(BaseModel):
    n: int
    material_id: int
    filename: str
    page: int | None


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    role: MessageRole
    content: str
    route: Route | None
    citations: list[Citation] | None
    created_at: datetime


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    scope: str | None
    created_at: datetime
    updated_at: datetime


class ConversationDetail(ConversationOut):
    messages: list[MessageOut]


class ChatStarters(BaseModel):
    """Example questions for an empty chat, per category."""

    book: list[str]
    lecture: list[str]
    lab: list[str]
