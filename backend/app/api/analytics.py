"""
Teacher analytics for one course (M6): routes, top questions, "not found" gaps, cost.

Only the course's teacher (or an admin) can open it. By default only students'
questions count — the teacher trying the chat would otherwise skew the numbers.
"""

from typing import Annotated

from fastapi import APIRouter, Query

from app.analytics import stats
from app.api.courses import get_managed_course
from app.api.deps import CurrentUser, DbSession
from app.schemas.admin import CourseAnalytics

router = APIRouter(prefix="/courses/{course_id}", tags=["analytics"])


@router.get("/analytics", response_model=CourseAnalytics)
def course_analytics(
    course_id: int,
    user: CurrentUser,
    db: DbSession,
    days: Annotated[int, Query(ge=1, le=365)] = 30,
    students_only: bool = True,
) -> CourseAnalytics:
    course = get_managed_course(db, course_id, user)
    since = stats.since_days(days)
    pairs = stats.load_pairs(db, since, course.id, students_only)
    return CourseAnalytics(
        days=days,
        students_only=students_only,
        summary=stats.summarize(pairs).__dict__,
        per_day=stats.per_day(pairs, days),
        top_questions=stats.top_questions(pairs),
        not_found=stats.not_found_questions(pairs),
        faq_hits=stats.faq_hits(db, pairs),
        drafts=stats.draft_usage(db, since, course.id),
    )
