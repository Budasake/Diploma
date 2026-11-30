"""
DraftGenerator (M4): one Gemini call per material writes a summary, glossary terms
and quiz questions. Everything is saved as a *draft* for the teacher to review.

    material file --parse--> pages [Хуудас N] --(sample if long)--> one prompt
        --Gemini, JSON mode--> {"summary", "glossary": [...], "quiz": [...]}
        --check every item--> Summary / GlossaryTerm / QuizQuestion (review_status = draft)

Like citations in the chat, page numbers are checked in code: a page that doesn't
exist in the file is dropped (set to None), never trusted blindly. Broken items
(e.g. a quiz question without 4 options) are skipped, the rest are kept.
"""

import json
import logging
import random
import re
from datetime import UTC, datetime

from pydantic import BaseModel, ValidationError
from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.ai import embeddings
from app.ai.llm import generate_json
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
2. Монгол хэлээр (кирилл) бич. Материал англи хэлтэй бол монголоор тайлбарла; мэргэжлийн нэр томьёоны эх хэлбэрийг хаалтанд үлдээ, жишээ нь «Хийсвэр машин (abstract machine)».
3. Материалд «[Хуудас N]» тэмдэг байгаа бол тухайн мэдээлэл аль хуудсанд байгааг "page" талбарт тоогоор бич. Тэмдэг байхгүй бол null.
4. Зөвхөн JSON буцаа, өөр текст бүү нэм."""

PROMPT = """МАТЕРИАЛ: «{filename}»{sampled}

{text}

---
Дээрх материалаас дараах JSON-ыг бэлтгэ:
{{
  "summary": "Материалын гол санааг 120–300 үгээр. Эхэнд 1–2 өгүүлбэрийн ерөнхий тайлбар, дараа нь «- » эхэлсэн 4–8 гол санаа.",
  "glossary": [
    {{"term": "нэр томьёо", "definition": "1–3 өгүүлбэрийн тодорхойлолт", "page": 3}}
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
glossary: материалын хамгийн чухал {glossary_count} нэр томьёо. quiz: ойлголтыг шалгах {quiz_count} асуулт, яг 4 сонголттой, зөвхөн нэг нь зөв, бусад нь үнэмшилтэй боловч буруу."""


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
            prompt = PROMPT.format(
                filename=material.filename,
                sampled=" (урт файл тул хуудсуудаас жигд түүвэрлэв)" if sampled else "",
                text=text,
                glossary_count=glossary_count,
                quiz_count=quiz_count,
            )
            result = generate_json(SYSTEM, prompt, schema=SCHEMA)
            drafts = parse_drafts(result.text, material.page_count)
            if not (drafts.summary or drafts.glossary or drafts.quiz):
                raise ValueError("model returned no usable drafts")
            save_drafts(db, material, drafts)

            job.status = JobStatus.done
            job.llm_model = result.model
            job.prompt_tokens = result.prompt_tokens
            job.output_tokens = result.output_tokens
            job.pages_used = pages_used
            job.finished_at = datetime.now(UTC)
            db.commit()
            log.info(
                "drafts for material %s: %s terms, %s questions",
                material.id,
                len(drafts.glossary),
                len(drafts.quiz),
            )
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


def save_drafts(db: Session, material: Material, drafts: Drafts) -> None:
    """Replace the material's unapproved drafts with new ones. Approved content stays."""
    not_approved = (ReviewStatus.draft, ReviewStatus.rejected)
    for model in (Summary, GlossaryTerm, QuizQuestion):
        db.execute(
            delete(model).where(
                model.material_id == material.id, model.review_status.in_(not_approved)
            )
        )
    approved_terms = {
        t.casefold()
        for t in db.scalars(
            select(GlossaryTerm.term).where(
                GlossaryTerm.material_id == material.id,
                GlossaryTerm.review_status == ReviewStatus.approved,
            )
        )
    }
    common = {"material_id": material.id, "course_id": material.course_id}
    if drafts.summary:
        db.add(Summary(content=drafts.summary, **common))
    terms = [t for t in drafts.glossary if t.term.casefold() not in approved_terms]
    vectors = embeddings.embed_texts([t.term for t in terms]) if terms else []
    db.add_all(
        GlossaryTerm(term=t.term, definition=t.definition, page=t.page, embedding=v, **common)
        for t, v in zip(terms, vectors, strict=True)
    )
    db.add_all(
        QuizQuestion(
            question=q.question,
            options=q.options,
            correct_index=q.correct_index,
            explanation=q.explanation,
            page=q.page,
            **common,
        )
        for q in drafts.quiz
    )


def fail_interrupted_jobs() -> None:
    """On server start: jobs still 'running' died with the old server process."""
    with SessionLocal() as db:
        db.execute(
            update(GenerationJob)
            .where(GenerationJob.status == JobStatus.running)
            .values(status=JobStatus.failed, error="interrupted", finished_at=datetime.now(UTC))
        )
        db.commit()
