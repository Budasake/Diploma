"""
Flashcards with the Leitner system: each student × term sits in a box 1–5.

    "Мэднэ" (known)       → next box, wait longer before showing it again
    "Мэдэхгүй" (unknown)  → back to box 1, due again right away (repeat this session)

Box → days until the card is due again. Box 4–5 = "mastered" in the progress page.
Spaced repetition: easy cards come back rarely, hard ones often.
"""

from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import FlashcardReview, GlossaryTerm, Material, MaterialStatus, ReviewStatus

INTERVAL_DAYS = {1: 0, 2: 1, 3: 3, 4: 7, 5: 16}
MASTERED_BOX = 4


def approved_terms_query(course_id: int, topic_id: int | None = None):
    query = (
        select(GlossaryTerm, Material.filename)
        .join(Material, Material.id == GlossaryTerm.material_id)
        .where(
            GlossaryTerm.course_id == course_id,
            GlossaryTerm.review_status == ReviewStatus.approved,
            Material.status == MaterialStatus.ready,
        )
    )
    if topic_id is not None:
        query = query.where(Material.topic_id == topic_id)
    return query


def next_box(box: int, known: bool) -> int:
    return min(5, box + 1) if known else 1


def record_review(
    db: Session, student_id: int, term_id: int, known: bool, now: datetime | None = None
) -> FlashcardReview:
    now = now or datetime.now(UTC)
    review = db.scalar(
        select(FlashcardReview).where(
            FlashcardReview.student_id == student_id, FlashcardReview.term_id == term_id
        )
    )
    if review is None:
        review = FlashcardReview(student_id=student_id, term_id=term_id, box=1, review_count=0)
        db.add(review)
    review.box = next_box(review.box, known)
    review.next_review_at = now + timedelta(days=INTERVAL_DAYS[review.box])
    review.review_count += 1
    review.last_reviewed_at = now
    return review


def due_cards(
    db: Session,
    course_id: int,
    student_id: int,
    topic_id: int | None,
    limit: int,
    now: datetime | None = None,
):
    """Cards to study now: reviewed cards that are due (oldest first), then new ones.

    Returns (cards, due_count, new_count, total, boxes): cards = [(term, filename, review|None)],
    boxes = how many of the scope's cards sit in Leitner box 1…5 (index 0 = box 1)."""
    now = now or datetime.now(UTC)
    rows = db.execute(approved_terms_query(course_id, topic_id).order_by(GlossaryTerm.id)).all()
    reviews = {
        r.term_id: r
        for r in db.scalars(
            select(FlashcardReview).where(
                FlashcardReview.student_id == student_id,
                FlashcardReview.term_id.in_([t.id for t, _ in rows]),
            )
        )
    }
    due = sorted(
        (
            (t, f, reviews[t.id])
            for t, f in rows
            if t.id in reviews and reviews[t.id].next_review_at <= now
        ),
        key=lambda x: x[2].next_review_at,
    )
    new = [(t, f, None) for t, f in rows if t.id not in reviews]
    boxes = [0] * 5
    for r in reviews.values():
        boxes[r.box - 1] += 1
    return (due + new)[:limit], len(due), len(new), len(rows), boxes
