"""
Follow-up question buttons under an answer — built in code, never by the LLM.

After an answer with citations, we look at the cited materials and offer up to
three next questions the student can click:

- «Хийсвэр машин гэж юу вэ?» for approved glossary terms of those materials (terms
  that appear in the answer first, then terms on the cited pages);
- «lecture3.pdf хураангуй» if that material has an approved summary.

Every suggestion is checked with the precomputed step (step 1b) before it is
offered, so clicking it is answered from teacher-approved content: no LLM call,
no cost. This keeps the thesis idea: the LLM is not the default answerer.
"""

import logging
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.precomputed import answer_from_approved
from app.models import GlossaryTerm, Material, ReviewStatus, Summary

log = logging.getLogger(__name__)

MAX_SUGGESTIONS = 3
MAX_TERMS = 2


def _short_term(term: str) -> str:
    """«Хийсвэр машин (abstract machine)» → «Хийсвэр машин» (shorter button)."""
    return re.sub(r"\s*\(.*\)\s*$", "", term).strip() or term


def follow_ups(
    db: Session, course_id: int, question: str, answer: str, citations: list[dict]
) -> list[str]:
    """Up to three clickable next questions; [] when nothing fits. Never raises."""
    try:
        return _follow_ups(db, course_id, question, answer, citations)
    except Exception:  # a missing button must never break the answer
        log.exception("follow-up suggestions failed")
        return []


def _follow_ups(
    db: Session, course_id: int, question: str, answer: str, citations: list[dict]
) -> list[str]:
    material_ids = list(dict.fromkeys(c["material_id"] for c in citations or []))
    if not material_ids:
        return []
    pages = {(c["material_id"], c.get("page")) for c in citations}
    asked = question.casefold()
    answered = answer.casefold()

    terms = db.execute(
        select(GlossaryTerm)
        .join(Material, Material.id == GlossaryTerm.material_id)
        .where(
            GlossaryTerm.material_id.in_(material_ids),
            GlossaryTerm.review_status == ReviewStatus.approved,
            Material.visible(),
        )
        .order_by(GlossaryTerm.id)
    ).scalars()

    def rank(t: GlossaryTerm) -> tuple[int, int]:
        name = _short_term(t.term).casefold()
        return (0 if name in answered else 1, 0 if (t.material_id, t.page) in pages else 1)

    candidates: list[str] = []
    for term in sorted(terms, key=rank):
        name = _short_term(term.term)
        if name.casefold() in asked:
            continue  # the student just asked about it
        candidates.append(f"{name} гэж юу вэ?")
        if len(candidates) >= MAX_TERMS * 2:  # a few spares in case a check fails
            break

    suggestions: list[str] = []
    for text in candidates:
        if len(suggestions) >= MAX_TERMS:
            break
        if text.casefold() != asked and answer_from_approved(db, course_id, text) is not None:
            suggestions.append(text)

    summary = db.execute(
        select(Material.filename)
        .join(Summary, Summary.material_id == Material.id)
        .where(
            Material.id == material_ids[0],
            Material.visible(),
            Summary.review_status == ReviewStatus.approved,
        )
    ).scalar()
    if summary and "хураангуй" not in asked:
        text = f"«{summary.rsplit('.', 1)[0]}» хураангуй"
        ready = answer_from_approved(db, course_id, text)
        # Only if it really opens *this* material's summary (not a "which one?" list).
        if ready and ready.citations and ready.citations[0]["material_id"] == material_ids[0]:
            suggestions.append(text)

    return suggestions[:MAX_SUGGESTIONS]
