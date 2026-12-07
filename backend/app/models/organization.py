"""The `organizations` table: schools, universities and companies users belong to.

The admin keeps this list; at sign-up every user picks one from it, so names stay
clean ("ШУТИС", not "Muis" / "muis " / "MUST") and can be used for filtering.
"""

import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class OrganizationKind(enum.StrEnum):
    university = "university"
    school = "school"
    company = "company"
    other = "other"


class Organization(Base):
    __tablename__ = "organizations"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160), unique=True)
    kind: Mapped[OrganizationKind] = mapped_column(
        Enum(
            OrganizationKind,
            name="organization_kind",
            values_callable=lambda e: [k.value for k in e],
        ),
        default=OrganizationKind.university,
    )
    # Hidden from the sign-up list when False; existing members keep it.
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self) -> str:
        return f"<Organization {self.id} {self.name}>"
