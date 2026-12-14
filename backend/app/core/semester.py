"""Semester weeks: a course's `starts_on` is the first day of week 1 (16 weeks)."""

from datetime import date, datetime, time, timedelta

from app.core.system_settings import LOCAL_TZ
from app.models import SEMESTER_WEEKS


def week_start(starts_on: date, week: int) -> datetime:
    """Midnight (Ulaanbaatar time) of the first day of semester week `week`."""
    day = starts_on + timedelta(days=7 * (week - 1))
    return datetime.combine(day, time.min, tzinfo=LOCAL_TZ)


def current_week(starts_on: date | None, now: datetime | None = None) -> int | None:
    """1–16 while the semester runs; None before it starts, after it ends, or if unset."""
    if starts_on is None:
        return None
    today = (now or datetime.now(LOCAL_TZ)).astimezone(LOCAL_TZ).date()
    days = (today - starts_on).days
    if days < 0:
        return None
    week = days // 7 + 1
    return week if week <= SEMESTER_WEEKS else None
