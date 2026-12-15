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

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai.precomputed import answer_from_approved
from app.ai.retrieval import Kinds
from app.models import FaqItem, GlossaryTerm, Material, ReviewStatus, Summary

log = logging.getLogger(__name__)

MAX_SUGGESTIONS = 3
MAX_TERMS = 2


def _short_term(term: str) -> str:
    """«Хийсвэр машин (abstract machine)» → «Хийсвэр машин» (shorter button)."""
    return re.sub(r"\s*\(.*\)\s*$", "", term).strip() or term


def follow_ups(
    db: Session,
    course_id: int,
    question: str,
    answer: str,
    citations: list[dict],
    kinds: Kinds = None,
) -> list[str]:
    """Up to three clickable next questions; [] when nothing fits. Never raises.
    Each is checked in the same chat category, so a click is answered without the LLM."""
    try:
        return _follow_ups(db, course_id, question, answer, citations, kinds)
    except Exception:  # a missing button must never break the answer
        log.exception("follow-up suggestions failed")
        return []


def _follow_ups(
    db: Session,
    course_id: int,
    question: str,
    answer: str,
    citations: list[dict],
    kinds: Kinds = None,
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
        if text.casefold() == asked:
            continue
        if answer_from_approved(db, course_id, text, kinds) is not None:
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
        ready = answer_from_approved(db, course_id, text, kinds)
        # Only if it really opens *this* material's summary (not a "which one?" list).
        if ready and ready.citations and ready.citations[0]["material_id"] == material_ids[0]:
            suggestions.append(text)

    return suggestions[:MAX_SUGGESTIONS]


# ---------- example questions for an empty chat ----------

# Used when a category has nothing better to offer yet.
_FALLBACK = {
    "book": ["Энэ хичээл юуг судалдаг вэ?", "Хичээлийн үнэлгээ ямар вэ?"],
    "lecture": ["Энэ долоо хоногийн лекц юуны тухай вэ?"],
    "lab": ["Лабораторийн ажилд юу хийх вэ?"],
}
MAX_STARTERS = 3


def starters(db: Session, course_id: int, scope: str, kinds: Kinds) -> list[str]:
    """Up to three example questions for an empty chat in one category. Never raises.

    - «Ном»: the teacher's FAQ questions (answered from the FAQ, no LLM);
    - «Лекц»: a lecture summary and terms with approved drafts (no LLM);
    - «Лаборатори»: «labN даалгаварт юу хийх вэ?» for the newest lab files.
    Approved-content questions are checked with step 1b in that category first.
    """
    try:
        found = _starters(db, course_id, scope, kinds)
    except Exception:
        log.exception("chat starters failed")
        found = []
    for text in _FALLBACK.get(scope, []):
        if len(found) >= MAX_STARTERS:
            break
        if text not in found:
            found.append(text)
    return found[:MAX_STARTERS]


def _approved(db: Session, course_id: int, text: str, kinds: Kinds) -> bool:
    return answer_from_approved(db, course_id, text, kinds) is not None


def _starters(db: Session, course_id: int, scope: str, kinds: Kinds) -> list[str]:
    if scope == "book":
        return list(
            db.scalars(
                select(FaqItem.question)
                .where(FaqItem.course_id == course_id)
                .order_by(func.random())  # a different few each time the chat opens
                .limit(MAX_STARTERS)
            )
        )

    of_scope = (Material.course_id == course_id, Material.visible(), Material.kind.in_(kinds))
    found: list[str] = []
    # Newest week first: what the students are working on now.
    newest = (Material.week.desc().nulls_last(), Material.id.desc())

    summary = db.scalar(
        select(Material.filename)
        .join(Summary, Summary.material_id == Material.id)
        .where(*of_scope, Summary.review_status == ReviewStatus.approved)
        .order_by(*newest)
        .limit(1)
    )
    if summary:
        text = f"«{summary.rsplit('.', 1)[0]}» хураангуй"
        if _approved(db, course_id, text, kinds):
            found.append(text)

    terms = db.scalars(
        select(GlossaryTerm.term)
        .join(Material, Material.id == GlossaryTerm.material_id)
        .where(*of_scope, GlossaryTerm.review_status == ReviewStatus.approved)
        .order_by(*newest, GlossaryTerm.id)
        .limit(6)
    )
    for term in terms:
        if len(found) >= MAX_STARTERS - (1 if scope == "lab" else 0):
            break
        text = f"{_short_term(term)} гэж юу вэ?"
        if text not in found and _approved(db, course_id, text, kinds):
            found.append(text)

    if scope == "lab":
        files = db.scalars(select(Material.filename).where(*of_scope).order_by(*newest).limit(2))
        found = [f"«{name.rsplit('.', 1)[0]}» даалгаварт юу хийх вэ?" for name in files] + found
    return found[:MAX_STARTERS]
