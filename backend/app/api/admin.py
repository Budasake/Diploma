"""
Admin pages (M6): users, AI usage, system settings. Admins only (others get 403).

- Users: list/search, create (admins can't sign up themselves), change role,
  organization, deactivate. An admin can't demote or deactivate themself (so there is always
  at least one admin who can log in).
- AI usage: LLM calls and tokens for the whole system, per course and per day, and
  today's calls against the daily limit.
- Organizations: the list users pick from at sign-up (add, rename, hide, delete if empty).
- Settings: daily LLM limit, open registration.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError

from app.analytics import stats
from app.api.deps import CurrentUser, DbSession, require_role
from app.core import system_settings
from app.core.security import hash_password
from app.models import Course, Organization, SystemSetting, User, UserRole
from app.schemas.admin import (
    AdminUserCreate,
    AdminUserOut,
    AdminUserUpdate,
    CourseUsage,
    SettingsOut,
    SettingsUpdate,
    UsageOut,
)
from app.schemas.organization import OrganizationCreate, OrganizationOut, OrganizationUpdate

router = APIRouter(
    prefix="/admin", tags=["admin"], dependencies=[Depends(require_role(UserRole.admin))]
)


# ---------- users ----------


@router.get("/users", response_model=list[AdminUserOut])
def list_users(
    db: DbSession,
    q: str | None = None,
    role: UserRole | None = None,
    organization_id: int | None = None,
) -> list[User]:
    query = select(User).order_by(User.created_at.desc())
    if q and q.strip():
        like = f"%{q.strip()}%"
        query = query.where(or_(User.email.ilike(like), User.full_name.ilike(like)))
    if role is not None:
        query = query.where(User.role == role)
    if organization_id is not None:
        query = query.where(User.organization_id == organization_id)
    return list(db.scalars(query.limit(500)))


@router.post("/users", response_model=AdminUserOut, status_code=status.HTTP_201_CREATED)
def create_user(data: AdminUserCreate, db: DbSession) -> User:
    if db.scalar(select(User.id).where(User.email == data.email)) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="email_taken")
    if data.organization_id is not None:
        _get_organization(db, data.organization_id)
    user = User(
        email=data.email,
        full_name=data.full_name,
        role=data.role,
        password_hash=hash_password(data.password),
        organization_id=data.organization_id,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, detail="email_taken") from None
    db.refresh(user)
    return user


@router.patch("/users/{user_id}", response_model=AdminUserOut)
def update_user(user_id: int, data: AdminUserUpdate, admin: CurrentUser, db: DbSession) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="user_not_found")
    if user.id == admin.id and (
        (data.role is not None and data.role != UserRole.admin) or data.is_active is False
    ):
        raise HTTPException(status.HTTP_409_CONFLICT, detail="cannot_change_self")
    if data.role is not None:
        user.role = data.role
    if data.is_active is not None:
        user.is_active = data.is_active  # a deactivated user is logged out at the next request
    if data.full_name is not None:
        user.full_name = data.full_name.strip()
    if "organization_id" in data.model_fields_set:  # null = clear it
        if data.organization_id is not None:
            _get_organization(db, data.organization_id)
        user.organization_id = data.organization_id
    db.commit()
    db.refresh(user)
    return user


# ---------- organizations ----------


def _get_organization(db: DbSession, org_id: int) -> Organization:
    org = db.get(Organization, org_id)
    if org is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="organization_not_found")
    return org


def _organization_out(org: Organization, user_count: int) -> OrganizationOut:
    return OrganizationOut(
        id=org.id,
        name=org.name,
        kind=org.kind,
        is_active=org.is_active,
        created_at=org.created_at,
        user_count=user_count,
    )


def _user_count(db: DbSession, org_id: int) -> int:
    return db.scalar(select(func.count(User.id)).where(User.organization_id == org_id)) or 0


@router.get("/organizations", response_model=list[OrganizationOut])
def list_organizations(db: DbSession) -> list[OrganizationOut]:
    counts = dict(
        db.execute(
            select(User.organization_id, func.count(User.id))
            .where(User.organization_id.is_not(None))
            .group_by(User.organization_id)
        ).all()
    )
    orgs = db.scalars(select(Organization).order_by(Organization.kind, Organization.name))
    return [_organization_out(o, counts.get(o.id, 0)) for o in orgs]


@router.post("/organizations", response_model=OrganizationOut, status_code=status.HTTP_201_CREATED)
def create_organization(data: OrganizationCreate, db: DbSession) -> OrganizationOut:
    org = Organization(name=data.name, kind=data.kind)
    db.add(org)
    _commit_unique_name(db)
    db.refresh(org)
    return _organization_out(org, _user_count(db, org.id))


@router.patch("/organizations/{org_id}", response_model=OrganizationOut)
def update_organization(org_id: int, data: OrganizationUpdate, db: DbSession) -> OrganizationOut:
    org = _get_organization(db, org_id)
    for key, value in data.model_dump(exclude_none=True).items():
        setattr(org, key, value)
    _commit_unique_name(db)
    db.refresh(org)
    return _organization_out(org, _user_count(db, org.id))


@router.delete("/organizations/{org_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_organization(org_id: int, db: DbSession) -> None:
    """Only an empty one can be deleted; one with members can be hidden instead."""
    org = _get_organization(db, org_id)
    if _user_count(db, org.id):
        raise HTTPException(status.HTTP_409_CONFLICT, detail="organization_in_use")
    db.delete(org)
    db.commit()


def _commit_unique_name(db: DbSession) -> None:
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, detail="organization_exists") from None


# ---------- AI usage ----------


@router.get("/usage", response_model=UsageOut)
def usage(db: DbSession, days: Annotated[int, Query(ge=1, le=365)] = 30) -> UsageOut:
    """Everything counts here (teachers' test questions cost tokens too)."""
    since = stats.since_days(days)
    pairs = stats.load_pairs(db, since, students_only=False)

    by_course: dict[int, list] = {}
    for p in pairs:
        by_course.setdefault(p.course_id, []).append(p)
    courses = []
    for course in db.scalars(select(Course).order_by(Course.id)):
        s = stats.summarize(by_course.get(course.id, []))
        d = stats.draft_usage(db, since, course.id)
        courses.append(
            CourseUsage(
                course_id=course.id,
                title=course.title,
                teacher_name=course.teacher.full_name,
                questions=s.total,
                llm_calls=s.llm_calls,
                llm_share=s.llm_share,
                tokens=s.prompt_tokens + s.output_tokens + d["prompt_tokens"] + d["output_tokens"],
                draft_jobs=d["jobs"],
            )
        )
    courses.sort(key=lambda c: (-c.tokens, -c.questions))

    roles = dict(db.execute(select(User.role, func.count(User.id)).group_by(User.role)).all())
    inactive = db.scalar(select(func.count(User.id)).where(User.is_active.is_(False)))
    return UsageOut(
        days=days,
        summary=stats.summarize(pairs).__dict__,
        per_day=stats.per_day(pairs, days),
        courses=courses,
        drafts=stats.draft_usage(db, since),
        today={
            "llm_calls": system_settings.llm_calls_today(db),
            "limit": system_settings.get_setting(db, "daily_llm_limit"),
        },
        users={
            "student": roles.get(UserRole.student, 0),
            "teacher": roles.get(UserRole.teacher, 0),
            "admin": roles.get(UserRole.admin, 0),
            "inactive": inactive or 0,
        },
    )


# ---------- settings ----------


@router.get("/settings", response_model=SettingsOut)
def get_settings_(db: DbSession) -> dict:
    return system_settings.all_settings(db)


@router.patch("/settings", response_model=SettingsOut)
def update_settings(data: SettingsUpdate, admin: CurrentUser, db: DbSession) -> dict:
    for key, value in data.model_dump(exclude_none=True).items():
        try:
            value = system_settings.validate(key, value)
        except ValueError as exc:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from None
        row = db.get(SystemSetting, key)
        if row is None:
            db.add(SystemSetting(key=key, value=value, updated_by_id=admin.id))
        else:
            row.value = value
            row.updated_by_id = admin.id
    db.commit()
    return system_settings.all_settings(db)
