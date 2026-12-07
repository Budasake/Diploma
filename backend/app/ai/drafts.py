"""
DraftGenerator (M4): one Gemini call per material writes a summary, glossary terms
and quiz questions. Everything is saved as a *draft* for the teacher to review.

    material file --parse--> pages [Хуудас N] --(sample if long)--> one prompt
        --Gemini, JSON mode--> {"summary", "glossary": [...], "quiz": [...]}
        --check every item--> Summary / GlossaryTerm / QuizQuestion (review_status = draft)

Like citations in the chat, page numbers are checked in code: a page that doesn't
exist in the file is dropped (set to None), never trusted blindly. Broken items
(e.g. a quiz question without 4 options) are skipped, the rest are kept.

Running it again *adds* to what the material already has (nothing is deleted):
- no second summary while one is approved or waiting for review (only a rejected
  summary is replaced by a new one);
- Gemini is shown the existing terms and questions and asked for new ones, and the
  code still skips duplicates: same term (also by its name in brackets or the same
  meaning), or a question worded (almost) the same. Rejected items count too, so the
  AI doesn't propose them again. The job's `stats` says what was added / skipped.
"""

import json
import logging
import random
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from difflib import SequenceMatcher

import numpy as np
from pydantic import BaseModel, ValidationError
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.ai import embeddings
from app.ai.llm import generate_json
from app.ai.precomputed import _term_keys as term_keys
from app.core.config import get_settings
from app.core.db import SessionLocal
from app.ingest.parse import Page, parse_file
from app.ingest.pipeline import stored_path
from app.models import (
    GenerationJob,
    GlossaryTerm,
    JobStatus,
    Material,
    QuizQuestion,
    ReviewStatus,
    Summary,
)

log = logging.getLogger(__name__)

SYSTEM = """Чи их сургуулийн багшид туслах туслах. Багшийн хичээлийн материалаас оюутанд зориулсан сургалтын агуулгын НООРОГ бэлтгэнэ. Багш дараа нь шалгаж батална.

Дүрэм:
1. ЗӨВХӨН өгөгдсөн материалд байгаа мэдээллийг ашигла. Бүү зохио.
2. Хураангуй, тодорхойлолт, асуулт, тайлбарыг монгол хэлээр (кирилл) бич.
3. Нэр томьёо, гарчиг, нэрийг ОРЧУУЛАХГҮЙ — материалд байгаа хэлээр нь яг хэвээр үлдээ. Материал англи бол "term" талбарт зөвхөн англи нэр бич (жишээ нь "Abstract machine", "Binary search tree"), монгол орчуулга, хаалт бүү нэм. Монгол текст дотор ч англи нэр томьёог хэвээр нь хэрэглэ.
4. Материалд «[Хуудас N]» тэмдэг байгаа бол тухайн мэдээлэл аль хуудсанд байгааг "page" талбарт тоогоор бич. Тэмдэг байхгүй бол null.
5. Зөвхөн JSON буцаа, өөр текст бүү нэм."""

PROMPT = """МАТЕРИАЛ: «{filename}»{sampled}

{text}

---
Дээрх материалаас дараах JSON-ыг бэлтгэ:
{{
  "summary": "Материалын гол санааг 120–300 үгээр. Эхэнд 1–2 өгүүлбэрийн ерөнхий тайлбар, дараа нь «- » эхэлсэн 4–8 гол санаа.",
  "glossary": [
    {{"term": "нэр томьёо (материалд байгаа хэлээр, орчуулахгүй)", "definition": "1–3 өгүүлбэрийн тодорхойлолт", "page": 3}}
  ],
  "quiz": [
    {{
      "question": "асуулт",
      "options": ["хариулт A", "хариулт B", "хариулт C", "хариулт D"],
      "correct_index": 0,
      "explanation": "яагаад зөв болохыг 1–2 өгүүлбэрээр",
      "page": 3
    }}
  ]
}}
glossary: материалын хамгийн чухал {glossary_count} нэр томьёо. quiz: ойлголтыг шалгах {quiz_count} асуулт, яг 4 сонголттой, зөвхөн нэг нь зөв, бусад нь үнэмшилтэй боловч буруу.{existing}"""

# Added to the prompt when the material already has drafts.
EXISTING = """

---
АНХААР: энэ материалд аль хэдийн бэлтгэсэн зүйлс байна. Тэдгээрийг ДАВТАХГҮЙ, зөвхөн ШИНЭ зүйл бич.{summary_note}
Байгаа нэр томьёо: {terms}
Байгаа асуултууд:
{questions}"""
SUMMARY_EXISTS = '\nХураангуй аль хэдийн байгаа тул "summary" талбарт хоосон мөр "" бич.'
_PROMPT_TERMS = 80  # at most this many existing items are listed (prompt size)
_PROMPT_QUESTIONS = 50


# The exact shape Gemini must return (structured output).
_PAGE = {"type": ["integer", "null"]}
SCHEMA = {
    "type": "object",
    "properties": {
        "summary": {"type": "string"},
        "glossary": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "term": {"type": "string"},
                    "definition": {"type": "string"},
                    "page": _PAGE,
                },
                "required": ["term", "definition", "page"],
            },
        },
        "quiz": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "question": {"type": "string"},
                    "options": {"type": "array", "items": {"type": "string"}},
                    "correct_index": {"type": "integer"},
                    "explanation": {"type": "string"},
                    "page": _PAGE,
                },
                "required": ["question", "options", "correct_index", "explanation", "page"],
            },
        },
    },
    "required": ["summary", "glossary", "quiz"],
}


# ---------- checking what the model returned ----------


class _Term(BaseModel):
    term: str
    definition: str
    page: int | None = None


class _Question(BaseModel):
    question: str
    options: list[str]
    correct_index: int
    explanation: str | None = None
    page: int | None = None


class Drafts(BaseModel):
    summary: str | None = None
    glossary: list[_Term] = []
    quiz: list[_Question] = []


def parse_drafts(raw: str, page_count: int | None, rng: random.Random | None = None) -> Drafts:
    """Turn the model's JSON into clean drafts. Raises ValueError if it isn't JSON at all."""
    rng = rng or random.Random()
    text = raw.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)  # in case it adds a code fence
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"model did not return JSON: {exc}") from exc
    # Seen once without a schema: the object wrapped in a list, [{...}].
    if isinstance(data, list) and len(data) == 1:
        data = data[0]
    if not isinstance(data, dict):
        raise ValueError("model returned JSON that is not an object")

    def page_ok(page) -> int | None:
        return page if isinstance(page, int) and page_count and 1 <= page <= page_count else None

    out = Drafts()
    summary = data.get("summary")
    if isinstance(summary, str) and summary.strip():
        out.summary = summary.strip()

    seen: set[str] = set()
    for item in data.get("glossary") or []:
        try:
            term = _Term.model_validate(item)
        except ValidationError:
            continue
        term.term, term.definition = term.term.strip()[:200], term.definition.strip()
        key = term.term.casefold()
        if not term.term or not term.definition or key in seen:
            continue
        seen.add(key)
        term.page = page_ok(term.page)
        out.glossary.append(term)

    for item in data.get("quiz") or []:
        try:
            q = _Question.model_validate(item)
        except ValidationError:
            continue
        options = [o.strip() for o in q.options if isinstance(o, str)]
        if (
            not q.question.strip()
            or len(options) != 4
            or not all(options)
            or len({o.casefold() for o in options}) != 4
            or not 0 <= q.correct_index < 4
        ):
            continue
        # Models like to put the right answer first: shuffle so it is spread over A–D.
        correct = options[q.correct_index]
        rng.shuffle(options)
        out.quiz.append(
            _Question(
                question=q.question.strip(),
                options=options,
                correct_index=options.index(correct),
                explanation=(q.explanation or "").strip() or None,
                page=page_ok(q.page),
            )
        )
    return out


# ---------- building the prompt ----------


def material_text(pages: list[Page], max_chars: int) -> tuple[str, int, bool]:
    """The material as text with [Хуудас N] markers. Long files are *sampled*:
    evenly spread pages are kept until the size limit, so a 574-page book still
    fits one request (the summary then covers the whole book, not just its start).

    Returns (text, pages used, sampled?)."""
    pages = [p for p in pages if p.text.strip()]
    total = sum(len(p.text) for p in pages)
    sampled = total > max_chars
    if sampled:
        average = total / len(pages)
        keep = max(1, min(len(pages), int(max_chars / average)))
        step = len(pages) / keep
        pages = [pages[int(i * step)] for i in range(keep)]

    blocks, size = [], 0
    for p in pages:
        separator = 2 if blocks else 0  # the blank line between pages counts too
        block = (f"[Хуудас {p.number}]\n" if p.number else "") + p.text.strip()
        if size + separator + len(block) > max_chars:
            block = block[: max(0, max_chars - size - separator)]
            sampled = True
        if block:
            blocks.append(block)
            size += separator + len(block)
        if size >= max_chars:
            break
    return "\n\n".join(blocks), len(blocks), sampled


# ---------- what the material already has (duplicates) ----------

TERM_SIMILARITY = 0.92  # same meaning (embedding cosine) → the same term
QUESTION_SIMILARITY = 0.85  # wording ratio → the same question


def _norm(text: str) -> str:
    return " ".join(re.sub(r"[^\w\s]", " ", text.casefold()).split())


def _similar(a: str, b: str) -> bool:
    return a == b or SequenceMatcher(None, a, b).ratio() >= QUESTION_SIMILARITY


@dataclass
class Existing:
    """Everything already saved for the material, in any review state."""

    summary_live: bool = False  # an approved or draft summary exists
    term_names: list[str] = field(default_factory=list)
    term_keys: set[str] = field(default_factory=set)
    term_vectors: list = field(default_factory=list)
    questions: list[str] = field(default_factory=list)  # as written
    question_keys: list[str] = field(default_factory=list)  # normalized

    @property
    def empty(self) -> bool:
        return not (self.summary_live or self.term_names or self.questions)


def load_existing(db: Session, material_id: int) -> Existing:
    out = Existing()
    out.summary_live = (
        db.scalar(
            select(Summary.id).where(
                Summary.material_id == material_id,
                Summary.review_status != ReviewStatus.rejected,
            )
        )
        is not None
    )
    for t in db.scalars(select(GlossaryTerm).where(GlossaryTerm.material_id == material_id)):
        out.term_names.append(t.term)
        out.term_keys |= term_keys(t.term)
        if t.embedding is not None:
            out.term_vectors.append(np.asarray(t.embedding, dtype=float))
    for q in db.scalars(
        select(QuizQuestion.question).where(QuizQuestion.material_id == material_id)
    ):
        out.questions.append(q)
        out.question_keys.append(_norm(q))
    return out


def existing_prompt(existing: Existing) -> str:
    """The «don't repeat these» part of the prompt ('' for a material without drafts)."""
    if existing.empty:
        return ""
    terms = ", ".join(existing.term_names[:_PROMPT_TERMS]) or "—"
    questions = "\n".join(f"- {q[:150]}" for q in existing.questions[:_PROMPT_QUESTIONS]) or "—"
    return EXISTING.format(
        summary_note=SUMMARY_EXISTS if existing.summary_live else "",
        terms=terms,
        questions=questions,
    )


def _counts(chars: int) -> tuple[str, str]:
    """Ask for more terms/questions from bigger materials."""
    if chars < 5_000:
        return "3–6", "3–5"
    if chars < 20_000:
        return "6–12", "5–8"
    return "10–15", "8–10"


# ---------- the background job ----------


def run_job(job_id: int) -> None:
    """Background task: write drafts for the job's material."""
    settings = get_settings()
    with SessionLocal() as db:
        job = db.get(GenerationJob, job_id)
        if job is None:
            return
        try:
            material = db.get(Material, job.material_id)
            pages = parse_file(stored_path(material), material.file_type)
            text, pages_used, sampled = material_text(pages, settings.draft_max_chars)
            if not text:
                raise ValueError("material has no text")
            glossary_count, quiz_count = _counts(len(text))
            existing = load_existing(db, material.id)
            prompt = PROMPT.format(
                filename=material.filename,
                sampled=" (урт файл тул хуудсуудаас жигд түүвэрлэв)" if sampled else "",
                text=text,
                glossary_count=glossary_count,
                quiz_count=quiz_count,
                existing=existing_prompt(existing),
            )
            result = generate_json(SYSTEM, prompt, schema=SCHEMA)
            drafts = parse_drafts(result.text, material.page_count)
            if not (drafts.summary or drafts.glossary or drafts.quiz):
                raise ValueError("model returned no usable drafts")
            stats = save_drafts(db, material, drafts, existing)

            job.status = JobStatus.done
            job.llm_model = result.model
            job.prompt_tokens = result.prompt_tokens
            job.output_tokens = result.output_tokens
            job.pages_used = pages_used
            job.stats = stats
            job.finished_at = datetime.now(UTC)
            db.commit()
            log.info("drafts for material %s: %s", material.id, stats)
        except Exception as exc:
            db.rollback()
            log.exception("draft job %s failed", job_id)
            db.execute(
                update(GenerationJob)
                .where(GenerationJob.id == job_id)
                .values(
                    status=JobStatus.failed,
                    error=f"{type(exc).__name__}: {exc}"[:500],
                    finished_at=datetime.now(UTC),
                )
            )
            db.commit()


def save_drafts(
    db: Session, material: Material, drafts: Drafts, existing: Existing | None = None
) -> dict:
    """Add the new drafts, skipping anything the material already has. Nothing is deleted.

    Returns what happened: {"summary": "added" | "kept" | "none", "terms_added": n,
    "terms_skipped": n, "quiz_added": n, "quiz_skipped": n}."""
    existing = existing or load_existing(db, material.id)
    common = {"material_id": material.id, "course_id": material.course_id}
    stats = {"summary": "none", "terms_added": 0, "terms_skipped": 0}
    stats |= {"quiz_added": 0, "quiz_skipped": 0}

    if existing.summary_live:
        stats["summary"] = "kept"  # one summary per material is enough
    elif drafts.summary:
        db.add(Summary(content=drafts.summary, **common))
        stats["summary"] = "added"

    # Terms: same name (or its name in brackets), or the same meaning.
    keys = set(existing.term_keys)
    candidates = []
    for t in drafts.glossary:
        own = term_keys(t.term)
        if own & keys:
            stats["terms_skipped"] += 1
            continue
        keys |= own
        candidates.append(t)
    vectors = embeddings.embed_texts([t.term for t in candidates]) if candidates else []
    known = list(existing.term_vectors)
    for t, v in zip(candidates, vectors, strict=True):
        vector = np.asarray(v, dtype=float)
        if any(_cosine(vector, k) >= TERM_SIMILARITY for k in known):
            stats["terms_skipped"] += 1
            continue
        known.append(vector)
        db.add(
            GlossaryTerm(term=t.term, definition=t.definition, page=t.page, embedding=v, **common)
        )
        stats["terms_added"] += 1

    # Questions: the same or almost the same wording.
    seen = list(existing.question_keys)
    for q in drafts.quiz:
        key = _norm(q.question)
        if any(_similar(key, other) for other in seen):
            stats["quiz_skipped"] += 1
            continue
        seen.append(key)
        db.add(
            QuizQuestion(
                question=q.question,
                options=q.options,
                correct_index=q.correct_index,
                explanation=q.explanation,
                page=q.page,
                **common,
            )
        )
        stats["quiz_added"] += 1
    return stats


def _cosine(a: np.ndarray, b: np.ndarray) -> float:
    denominator = float(np.linalg.norm(a) * np.linalg.norm(b))
    return float(a @ b) / denominator if denominator else 0.0


def fail_interrupted_jobs() -> None:
    """On server start: jobs still 'running' died with the old server process."""
    with SessionLocal() as db:
        db.execute(
            update(GenerationJob)
            .where(GenerationJob.status == JobStatus.running)
            .values(status=JobStatus.failed, error="interrupted", finished_at=datetime.now(UTC))
        )
        db.commit()
