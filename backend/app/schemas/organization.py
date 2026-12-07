"""Shapes of organization data (schools, universities, companies)."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models import OrganizationKind


class OrganizationBrief(BaseModel):
    """What sign-up and user lists show."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    kind: OrganizationKind


class OrganizationOut(OrganizationBrief):
    """Admin view: also whether it's offered at sign-up and how many users it has."""

    is_active: bool
    user_count: int
    created_at: datetime


class OrganizationCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    kind: OrganizationKind = OrganizationKind.university

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        value = " ".join(value.split())
        if len(value) < 2:
            raise ValueError("name_too_short")
        return value


class OrganizationUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=160)
    kind: OrganizationKind | None = None
    is_active: bool | None = None

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str | None) -> str | None:
        return " ".join(value.split()) if value is not None else None
