"""
The answer router — the core idea of the thesis.

Every question tries the cheap steps first and stops at the first one that can
answer. The LLM is the *last* resort, not the default:

    1. rules       small talk ("сайн уу", "баярлалаа")            no AI at all
   1b. precomputed teacher-approved summary / glossary term (M4)  drafted once by AI, approved
    2. faq         teacher's FAQ question means the same          teacher's own answer
    3. cache       the same question was answered before          saved LLM answer
    4. not_found   no passage in the materials is relevant        honest "not found"
    5. llm         Gemini, given only the best passages           grounded answer + citations

`route_question()` decides the route. For steps 1–4 the answer is ready at once;
for step 5 it returns an `LLMPlan` that the chat endpoint streams to the student.
"""

import hashlib
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.llm import ChatTurn
from app.ai.precomputed import answer_from_approved
from app.ai.prompt import Source, build_question_turn, system_prompt
from app.ai.retrieval import HybridResult, Kinds, embed_query, search_faq, search_hybrid
from app.ai.rules import match_rule
from app.core.config import get_settings
from app.models import CachedAnswer, Course, Material, MaterialKind, Route

NOT_FOUND_REPLY = (
    "Уучлаарай, энэ асуултын хариулт энэ хичээлийн материалд олдсонгүй. "
    "Асуултаа өөрөөр томъёолж үзэх эсвэл багшаасаа асуугаарай."
)
# Added when the student searched one category only (book / lecture / lab).
NOT_FOUND_IN_CATEGORY = (
    " Эсвэл зүүн талаас өөр ангилал (Ном, Лекц, Лаборатори) сонгоод дахин асуугаарай."
)

# Words that usually point back to the previous message ("explain *that* more").
_FOLLOW_UP = re.compile(
    r"\b(үүнийг|түүнийг|үүний|түүний|үүнд|түүнд|дээрх|өмнөх|дахиад|дэлгэрэнгүй|жишээ|"
    r"тэгвэл|it|that|more|example)\b",
    re.IGNORECASE,
)


@dataclass
class RoutedAnswer:
    """A finished answer from steps 1–4."""

    route: Route
    text: str
    citations: list[dict] = field(default_factory=list)
    faq_item_id: int | None = None
    score: float | None = None


@dataclass
class LLMPlan:
    """Everything step 5 needs: the prompt, the numbered sources, and cache info."""

    system: str
    turns: list[ChatTurn]
    sources: list[Source]
    score: float
    question: str
    question_vector: list[float]
    materials_version: str
    cacheable: bool


def materials_version(db: Session, course_id: int, kinds: Kinds = None) -> str:
    """Fingerprint of the course's visible files. Changes when any file is added,
    replaced, removed, published or hidden — then old cached answers no longer match
    (so a hidden file can never come back through the cache). With `kinds` (the chat
    category) only those files count, so a category never reuses another one's answers."""
    where = [Material.course_id == course_id, Material.visible()]
    if kinds:
        where.append(Material.kind.in_(kinds))
    rows = db.execute(
        select(Material.id, Material.content_hash).where(*where).order_by(Material.id)
    ).all()
    return hashlib.sha256(",".join(f"{i}:{h}" for i, h in rows).encode()).hexdigest()


def _numbers(text: str) -> set[str]:
    return set(re.findall(r"\d+", text))


# A comparison question («X ба Y-ийн ялгаа», «харьцуулна уу») asks about two things.
# The embedding model still puts it very close to a question about one of them:
# «Интерпретатор ба компайлерын ялгаа юу вэ?» ↔ FAQ «Интерпретатор гэж юу вэ?» = 0.82
# (above the FAQ threshold), and the student got only the definition.
_COMPARISON = re.compile(r"ялга|харьцуул|\bvs\b|versus|differen|compar", re.IGNORECASE)


def _same_kind(asked: str, stored: str) -> bool:
    """A stored question (FAQ / cache) may answer the asked one only if both have the
    same numbers and both are — or both are not — comparisons."""
    return _numbers(stored) == _numbers(asked) and bool(_COMPARISON.search(stored)) == bool(
        _COMPARISON.search(asked)
    )


def passes_gate(found: HybridResult) -> bool:
    """Step 4: is anything in the materials relevant enough to ask the LLM?

    Meaning alone decides when it is clearly close (≥ 0.50). In the grey zone
    (0.40–0.50) a question keyword must also appear in the material. Measured in
    M3b: course questions 18/18 pass; off-topic questions stopped 8/10 (was 7/10).
    """
    settings = get_settings()
    if found.best_similarity >= settings.retrieval_strong_threshold:
        return True
    has_keyword = any(h.keyword_score > 0 for h in found.hits)
    return found.best_similarity >= settings.retrieval_threshold and has_keyword


def is_follow_up(question: str, history: list[ChatTurn]) -> bool:
    """A question that only makes sense together with the previous messages."""
    if not history:
        return False
    return len(question.split()) <= 3 or bool(_FOLLOW_UP.search(question))


def route_question(
    db: Session,
    course: Course,
    question: str,
    history: list[ChatTurn],
    kinds: Kinds = None,
) -> RoutedAnswer | LLMPlan:
    """`kinds` = the chat category the student picked (book / lecture / lab): approved
    content (1b), the cache and the search (3–5) use only those files; the teacher's
    FAQ (2) answers in the «Ном» category (and when no category is given)."""
    settings = get_settings()

    # 1. Rules: small talk.
    if (reply := match_rule(question)) is not None:
        return RoutedAnswer(Route.rule, reply)

    # 1b. Content the teacher approved: «3-р лекцийн хураангуй», «X гэж юу вэ?».
    if (ready := answer_from_approved(db, course.id, question, kinds)) is not None:
        return RoutedAnswer(Route.precomputed, ready.text, ready.citations, score=ready.score)

    vector = embed_query(question)
    # A follow-up ("дэлгэрэнгүй тайлбарла") refers to the previous message, so it is
    # not a question on its own: it must not match the FAQ or the cache. (A short,
    # vague phrase can land close to an unrelated FAQ question — seen in testing:
    # «Дэлгэрэнгүй тайлбарлана уу» → «Пролог гэж юу вэ?» at 0.76.)
    follow_up = is_follow_up(question, history)

    # 2. Teacher FAQ — course rules, grading, dates: part of the «Ном» category (the
    # course book and syllabus); lecture and lab chats skip it.
    # Numbers must match: «3-р долоо хоног» and «4-р долоо хоног» look almost the same
    # to the embedding model, but they are different questions. So must the kind:
    # «X ба Y-ийн ялгаа» is not answered by «X гэж юу вэ?».
    use_faq = not kinds or MaterialKind.book in kinds
    faq = (
        []
        if follow_up or not use_faq
        else [
            hit
            for hit in search_faq(db, course.id, vector, limit=5)
            if _same_kind(question, hit.item.question)
        ][:2]
    )
    if faq and faq[0].similarity >= settings.faq_threshold:
        best = faq[0]
        text = best.item.answer
        # Two FAQ questions match almost equally (e.g. «шалгалт хэзээ» → midterm
        # or final?): show the second one too instead of guessing.
        if (
            len(faq) > 1
            and faq[1].similarity >= settings.faq_threshold
            and best.similarity - faq[1].similarity < 0.05
        ):
            text += (
                f"\n\nТа үүнийг асуусан байж магадгүй: «{faq[1].item.question}»\n"
                f"{faq[1].item.answer}"
            )
        return RoutedAnswer(Route.faq, text, faq_item_id=best.item.id, score=best.similarity)

    # 3. Semantic answer cache (same course, same version of the materials).
    version = materials_version(db, course.id, kinds)
    if not follow_up:
        distance = CachedAnswer.embedding.cosine_distance(vector)
        row = db.execute(
            select(CachedAnswer, distance)
            .where(CachedAnswer.course_id == course.id, CachedAnswer.materials_version == version)
            .order_by(distance)
            .limit(1)
        ).first()
        if row is not None:
            cached, d = row
            similarity = round(1 - float(d), 4)
            # "3-р лаборатори" must not reuse the answer for "4-р", nor a comparison
            # the answer for a single term (and the other way round).
            if similarity >= settings.cache_threshold and _same_kind(question, cached.question):
                cached.hit_count += 1
                cached.last_hit_at = datetime.now(UTC)
                db.commit()
                return RoutedAnswer(
                    Route.cache, cached.answer, citations=cached.citations, score=similarity
                )

    # 4. Retrieval gate: is anything in the materials relevant at all?
    # For a follow-up ("дэлгэрэнгүй тайлбарла"), search together with the previous
    # question so the topic being discussed is still found.
    previous = next((t.text for t in reversed(history) if t.role == "user"), "")
    search_text = f"{previous} {question}" if follow_up and previous else question
    search_vector = embed_query(search_text) if search_text != question else vector
    # Hybrid = meaning + keywords (M3b): finds exact terms and slide titles too.
    found = search_hybrid(
        db, course.id, search_text, search_vector, limit=settings.retrieval_top_k, kinds=kinds
    )
    hits = found.hits
    # The gate looks at *meaning* only (best of all candidates): a shared word alone
    # (e.g. «Монгол») must not make an off-topic question look answerable.
    best_score = found.best_similarity
    if not passes_gate(found):
        reply = NOT_FOUND_REPLY + (NOT_FOUND_IN_CATEGORY if kinds else "")
        return RoutedAnswer(Route.not_found, reply, score=best_score or None)

    # 5. LLM with the relevant passages only.
    # Keep passages that are close in meaning OR contain the question's keywords.
    relevant = [
        h for h in hits if h.similarity >= settings.retrieval_threshold or h.keyword_score > 0
    ]
    sources = [Source(n, hit) for n, hit in enumerate(relevant, start=1)]
    turns = history[-4:] + [ChatTurn("user", build_question_turn(question, sources))]
    return LLMPlan(
        system=system_prompt(course.title),
        turns=turns,
        sources=sources,
        score=best_score,
        question=question,
        question_vector=vector,
        materials_version=version,
        cacheable=not follow_up,
    )
