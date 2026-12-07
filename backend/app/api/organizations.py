"""Public list of organizations for the sign-up form (no login needed)."""

from fastapi import APIRouter
from sqlalchemy import select

from app.api.deps import DbSession
from app.models import Organization
from app.schemas.organization import OrganizationBrief

router = APIRouter(prefix="/organizations", tags=["organizations"])


@router.get("", response_model=list[OrganizationBrief])
def list_organizations(db: DbSession) -> list[Organization]:
    """Only the ones the admin offers (is_active); sorted by kind, then name."""
    query = (
        select(Organization)
        .where(Organization.is_active.is_(True))
        .order_by(Organization.kind, Organization.name)
    )
    return list(db.scalars(query))
