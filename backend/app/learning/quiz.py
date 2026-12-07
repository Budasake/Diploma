"""
Quizzes: pick approved questions, grade on the server.

The student never receives `correct_index` before submitting, so the answers can't be
read from the page. Grading happens here, from the saved question ids of the attempt.
"""

import random
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Material,
    QuizAnswer,
    QuizAttempt,
    QuizQuestion,
    ReviewStatus,
)


def approved_questions_query(course_id: int, topic_id: int | None = None):
    """Approved questions of the course's visible (published) materials (optionally one topic)."""
    query = (
        select(QuizQuestion)
        .join(Material, Material.id == QuizQuestion.material_id)
        .where(
            QuizQuestion.course_id == course_id,
            QuizQuestion.review_status == ReviewStatus.approved,
            Material.visible(),
        )
    )
    if topic_id is not None:
        query = query.where(Material.topic_id == topic_id)
    return query


def build_quiz(
    db: Session,
    course_id: int,
    student_id: int,
    topic_id: int | None,
    size: int,
    rng: random.Random | None = None,
) -> tuple[QuizAttempt, list[QuizQuestion]] | None:
    """A new attempt with up to `size` random questions, or None if there are none."""
    questions = list(db.scalars(approved_questions_query(course_id, topic_id)))
    if not questions:
        return None
    picked = (rng or random).sample(questions, min(size, len(questions)))
    attempt = QuizAttempt(
        student_id=student_id,
        course_id=course_id,
        topic_id=topic_id,
        question_ids=[q.id for q in picked],
        total=len(picked),
    )
    db.add(attempt)
    db.flush()
    return attempt, picked


@dataclass
class GradedItem:
    question_id: int
    question: QuizQuestion | None  # None if the teacher deleted it meanwhile
    chosen_index: int | None
    is_correct: bool


def grade(db: Session, attempt: QuizAttempt, answers: dict[int, int | None]) -> list[GradedItem]:
    """Save the answers and the score. Unknown or out-of-range choices count as skipped."""
    items = []
    for qid in attempt.question_ids:
        question = db.get(QuizQuestion, qid)
        chosen = answers.get(qid)
        if chosen is not None and not 0 <= chosen < 4:
            chosen = None
        correct = question is not None and chosen == question.correct_index
        db.add(
            QuizAnswer(
                attempt_id=attempt.id,
                question_id=question.id if question else None,
                chosen_index=chosen,
                is_correct=correct,
            )
        )
        items.append(GradedItem(qid, question, chosen, correct))
    attempt.score = sum(i.is_correct for i in items)
    attempt.finished_at = datetime.now(UTC)
    return items


def practice_question(
    db: Session, course_id: int, citations: list[dict], rng: random.Random | None = None
) -> QuizQuestion | None:
    """One approved question about what an answer just cited (the «check yourself» card).

    Prefers questions from the cited pages, then nearby pages (±2), then anywhere in
    the cited materials. None if those materials have no approved questions.
    """
    pages: dict[int, set[int]] = {}
    for c in citations or []:
        pages.setdefault(c["material_id"], set())
        if c.get("page"):
            pages[c["material_id"]].add(c["page"])
    if not pages:
        return None
    questions = list(
        db.scalars(approved_questions_query(course_id).where(QuizQuestion.material_id.in_(pages)))
    )

    def distance(q: QuizQuestion) -> int:
        cited = pages[q.material_id]
        if not cited or q.page is None:
            return 3
        return min(abs(q.page - p) for p in cited)

    for limit in (0, 2, None):
        pool = [q for q in questions if limit is None or distance(q) <= limit]
        if pool:
            return (rng or random).choice(pool)
    return None
