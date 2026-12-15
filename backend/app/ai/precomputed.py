"""
Step 1b of the answer router (M4): answer from content the teacher already approved.

Two kinds of questions are recognised by simple patterns — no LLM:

- **Summary**: «3-р лекцийн хураангуй», «lab2-ийн товч агуулга» → the approved summary
  of the material whose file name matches (numbers and words of the file name).
- **Term**: «Хийсвэр машин гэж юу вэ?», «What is a lexer?» → the approved glossary
  definition, if the asked term is the same term (exact, or the same meaning ≥ 0.85).

Anything else (or no approved content) returns None and the router goes on to the
FAQ, cache, gate and LLM steps. Strict matching on purpose: a wrong "ready" answer
would be worse than one more LLM call.
"""

import re
from dataclasses import dataclass

from sqlalchemy import select, true
from sqlalchemy.orm import Session

from app.ai.retrieval import Kinds, embed_query
from app.core.config import get_settings
from app.learning.quiz import approved_questions_query
from app.models import GlossaryTerm, Material, ReviewStatus, Summary

_SUMMARY = re.compile(
    r"(хураангуй|хураангуйл|товчлол|товч агуулга|гол санаа|summary|summari[sz]e)", re.IGNORECASE
)
# Words that only say "give me the summary" — if nothing else is left, the student
# didn't name a material, and we show which summaries exist.
_SUMMARY_FILLER = re.compile(
    r"\b(хураангуй\w*|товчлол\w*|товч|агуулга\w*|гол|санаа\w*|summary|summari[sz]e|"
    r"өг\w*|гарга\w*|хэл\w*|харуул\w*|бич\w*|үзүүл\w*|надад|материал\w*|файл\w*|"
    r"хичээл\w*|лекц\w*|лаб\w*|юу|вэ|уу|үү|бэ|болох|of|the|me|please|give|show)\b",
    re.IGNORECASE,
)
# «Надад сорил өгөөч», «quiz me» — a request for a quiz, nothing else (M5). «Тест хэзээ
# болох вэ?» is a question about the exam and must go on to the FAQ, so the whole
# message has to be the request.
_QUIZ = re.compile(r"\b(сорил\w*|тест\w*|quiz\w*)\b", re.IGNORECASE)
_QUIZ_FILLER = re.compile(
    r"\b(сорил\w*|тест\w*|quiz\w*|өг\w*|ав\w*|хий\w*|эхл\w*|надад|намайг|нэг|шалга\w*|"
    r"өөрийгөө|хүсэж|байна|байн|уу|үү|me|give|start|please|take|a)\b",
    re.IGNORECASE,
)
_TERM = [
    re.compile(r"^(?P<term>.+?)\s+(гэж|гэдэг|гэгч)(\s+нь)?\s+(юу|юуг|ямар|хэн)\b", re.IGNORECASE),
    re.compile(r"^(?P<term>.+?)\s*[-–]?\s*(ийн|ын|ний|ы|ий)?\s+тодорхойлолт", re.IGNORECASE),
    re.compile(r"^what\s+(is|are)\s+(an?\s+|the\s+)?(?P<term>.+?)\s*\??$", re.IGNORECASE),
    re.compile(r"^define\s+(?P<term>.+?)\s*\??$", re.IGNORECASE),
]
# «Энэ гэж юу вэ?» refers to something earlier — not a term.
_NOT_A_TERM = {"энэ", "тэр", "үүнийг", "түүнийг", "энэ нь", "тэр нь", "it", "this", "that"}


@dataclass
class PrecomputedAnswer:
    text: str
    citations: list[dict]
    score: float | None = None


def _words(text: str) -> set[str]:
    return {w for w in re.findall(r"\w+", text.casefold()) if len(w) >= 2 or w.isdigit()}


def _split_words(text: str) -> set[str]:
    # «lecture3» / «lab2-ийн» → «lecture», «3» / «lab», «2», «ийн»: numbers are often
    # glued to the word, in file names and in questions alike.
    return _words(re.sub(r"(\d+)", r" \1 ", text))


def _file_words(filename: str) -> set[str]:
    return _split_words(filename.rsplit(".", 1)[0])


def _clean(text: str) -> str:
    text = re.sub(r"[«»\"“”'`?!.,:;]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def answer_from_approved(
    db: Session, course_id: int, question: str, kinds: Kinds = None
) -> PrecomputedAnswer | None:
    """`kinds` = the chat category: summaries and terms come only from those files."""
    question = _clean(question)
    if not question:
        return None
    if _SUMMARY.search(question):
        return _summary_answer(db, course_id, question, kinds)
    if _QUIZ.search(question) and not _QUIZ_FILLER.sub(" ", question).strip():
        return _quiz_answer(db, course_id)
    return _term_answer(db, course_id, question, kinds)


def _of_kinds(kinds: Kinds):
    return Material.kind.in_(kinds) if kinds else true()


def _quiz_answer(db: Session, course_id: int) -> PrecomputedAnswer | None:
    """Point to the quiz page; the quiz itself is not run inside the chat."""
    count = len(db.scalars(approved_questions_query(course_id)).all())
    if count == 0:
        return None
    return PrecomputedAnswer(
        text=(
            f"Энэ хичээлд багшийн баталсан {count} сорилын асуулт байна. "
            "Хичээлийн хуудасны «Сорил» хэсэгт орж өөрийгөө шалгаарай — "
            "дуусахад оноо, зөв хариулт, тайлбар болон эх материалын хуудсыг харуулна."
        ),
        citations=[],
    )


def _summary_answer(
    db: Session, course_id: int, question: str, kinds: Kinds = None
) -> PrecomputedAnswer | None:
    rows = db.execute(
        select(Summary, Material.filename)
        .join(Material, Material.id == Summary.material_id)
        .where(
            Material.course_id == course_id,
            Material.visible(),
            _of_kinds(kinds),
            Summary.review_status == ReviewStatus.approved,
        )
        .order_by(Material.id)
    ).all()
    if not rows:
        return None

    asked = _split_words(question)
    asked_numbers = {w for w in asked if w.isdigit()}

    def score(filename: str) -> int:
        words = _file_words(filename)
        numbers = {w for w in words if w.isdigit()}
        if asked_numbers and numbers and not asked_numbers & numbers:
            return -1  # «3-р лекц» must not get lecture 4
        return len(asked & words)

    scored = sorted(((score(f), s, f) for s, f in rows), key=lambda r: -r[0])
    best = scored[0]
    clear_winner = best[0] > 0 and (len(scored) == 1 or scored[1][0] < best[0])
    # Nothing but "give me a summary" left after removing the filler words?
    only_asks_for_summary = not _SUMMARY_FILLER.sub(" ", question).strip()
    if clear_winner or (len(rows) == 1 and only_asks_for_summary):
        summary, filename = best[1], best[2]
        return PrecomputedAnswer(
            text=f"«{filename}» материалын хураангуй (багш баталсан):\n\n{summary.content} [1]",
            citations=[
                {"n": 1, "material_id": summary.material_id, "filename": filename, "page": None}
            ],
        )

    # A topic was asked («стекийн хураангуй») but no file name matches: let the
    # normal steps answer it. Only "give me a summary": list what exists.
    if not only_asks_for_summary:
        return None
    names = "\n".join(f"- {f}" for _, f in rows)
    return PrecomputedAnswer(
        text=(
            "Аль материалын хураангуйг үзэх вэ? Багшийн баталсан хураангуйтай материалууд:\n"
            f"{names}\n\nЖишээ нь: «{rows[0][1]} хураангуй»"
        ),
        citations=[],
    )


def _extract_term(question: str) -> str | None:
    for pattern in _TERM:
        if match := pattern.match(question):
            term = match.group("term").strip()
            if term.casefold() in _NOT_A_TERM or len(term.split()) > 6:
                return None
            return term
    return None


def _term_keys(term: str) -> set[str]:
    """«Хийсвэр машин (abstract machine)» can be asked as either name."""
    keys = {term.casefold()}
    if match := re.match(r"^(.*?)\s*\((.+)\)\s*$", term):
        keys |= {match.group(1).casefold(), match.group(2).casefold()}
    return {_clean(k) for k in keys if k.strip()}


def _term_answer(
    db: Session, course_id: int, question: str, kinds: Kinds = None
) -> PrecomputedAnswer | None:
    asked = _extract_term(question)
    if asked is None:
        return None
    base = (
        select(GlossaryTerm, Material.filename)
        .join(Material, Material.id == GlossaryTerm.material_id)
        .where(
            Material.course_id == course_id,
            Material.visible(),
            _of_kinds(kinds),
            GlossaryTerm.review_status == ReviewStatus.approved,
        )
    )
    key = _clean(asked).casefold()
    hit, score = None, None
    for term, filename in db.execute(base).all():
        if key in _term_keys(term.term):
            hit, score = (term, filename), 1.0
            break
    if hit is None:
        distance = GlossaryTerm.embedding.cosine_distance(embed_query(asked))
        row = db.execute(base.add_columns(distance).order_by(distance).limit(1)).first()
        if row is None:
            return None
        term, filename, d = row
        similarity = round(1 - float(d), 4)
        if similarity < get_settings().glossary_threshold:
            return None
        hit, score = (term, filename), similarity

    term, filename = hit
    return PrecomputedAnswer(
        text=f"{term.term} — {term.definition} [1]\n\n(Багшийн баталсан нэр томьёоны тайлбар)",
        citations=[
            {"n": 1, "material_id": term.material_id, "filename": filename, "page": term.page}
        ],
        score=score,
    )
