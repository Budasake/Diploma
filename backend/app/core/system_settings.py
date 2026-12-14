"""
Settings the admin can change at run time (stored in the `system_settings` table).

    daily_llm_limit    how many LLM calls (chat answers + draft jobs) the whole system may
                       make per day; 0 = no limit. Protects the Gemini free-tier quota —
                       when it is reached, the chat says so instead of failing randomly.
    registration_open  may students create their own account? (off = only the admin adds users)

"Today" is counted in Mongolian time (Asia/Ulaanbaatar), not UTC.
"""

from dataclasses import dataclass
from datetime import datetime, time
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import GenerationJob, LabSubmission, Message, Route, SystemSetting

LOCAL_TZ = ZoneInfo("Asia/Ulaanbaatar")


@dataclass(frozen=True)
class SettingSpec:
    type: type
    default: object
    minimum: int | None = None
    maximum: int | None = None


SPECS: dict[str, SettingSpec] = {
    "daily_llm_limit": SettingSpec(int, 500, minimum=0, maximum=100_000),
    "registration_open": SettingSpec(bool, True),
}


def validate(key: str, value: object) -> object:
    """The value converted to the right type; ValueError if the key or value is not allowed."""
    spec = SPECS.get(key)
    if spec is None:
        raise ValueError("unknown_setting")
    if spec.type is bool:
        if not isinstance(value, bool):
            raise ValueError("invalid_setting")
        return value
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("invalid_setting")
    if (spec.minimum is not None and value < spec.minimum) or (
        spec.maximum is not None and value > spec.maximum
    ):
        raise ValueError("invalid_setting")
    return value


def get_setting(db: Session, key: str):
    row = db.get(SystemSetting, key)
    return SPECS[key].default if row is None else row.value


def all_settings(db: Session) -> dict[str, object]:
    return {key: get_setting(db, key) for key in SPECS}


def start_of_today() -> datetime:
    """Midnight in Ulaanbaatar, as an aware datetime (compares fine with UTC timestamps)."""
    return datetime.combine(datetime.now(LOCAL_TZ).date(), time.min, tzinfo=LOCAL_TZ)


def llm_calls_today(db: Session) -> int:
    """LLM answers in the chat + draft jobs + AI lab reviews since midnight (the cost we limit)."""
    since = start_of_today()
    chat = db.scalar(
        select(func.count(Message.id)).where(
            Message.route == Route.llm, Message.created_at >= since
        )
    )
    drafts = db.scalar(
        select(func.count(GenerationJob.id)).where(GenerationJob.created_at >= since)
    )
    labs = db.scalar(
        select(func.count(LabSubmission.id)).where(
            LabSubmission.ai_model.is_not(None), LabSubmission.ai_reviewed_at >= since
        )
    )
    return (chat or 0) + (drafts or 0) + (labs or 0)


def llm_limit_reached(db: Session) -> bool:
    limit = get_setting(db, "daily_llm_limit")
    return bool(limit) and llm_calls_today(db) >= limit
