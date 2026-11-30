"""
Analytics from the chat log (M6).

Every assistant message records which router step answered it (`route`), how long it
took and — for LLM answers — the tokens. Pairing each answer with the question before
it gives everything the teacher and the admin need:

- route shares: how many questions were answered WITHOUT the LLM (the thesis claim)
- top questions: what students ask most → good candidates for the FAQ
- "not found" gaps: questions the materials could not answer → missing content
- tokens: what the LLM actually cost (chat answers + one-time draft jobs)

By default only *students'* questions are counted: the teacher trying the chat would
otherwise skew the numbers.
"""

import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.system_settings import LOCAL_TZ
from app.models import (
    Conversation,
    FaqItem,
    GenerationJob,
    Material,
    Message,
    MessageRole,
    Route,
    User,
    UserRole,
)

# Routes that answered without calling the LLM (error = nothing useful was answered).
NO_LLM = (Route.rule, Route.precomputed, Route.faq, Route.cache, Route.not_found)


@dataclass
class Pair:
    question: str
    answer: Message
    course_id: int


def normalize(question: str) -> str:
    """«Ирц хэдэн оноотой вэ?» and «ирц хэдэн оноотой вэ» count as the same question."""
    text = re.sub(r"[?!.,;:«»\"']", " ", question.casefold())
    return re.sub(r"\s+", " ", text).strip()


def load_pairs(
    db: Session, since: datetime, course_id: int | None = None, students_only: bool = True
) -> list[Pair]:
    query = (
        select(Message, Conversation.course_id)
        .join(Conversation, Conversation.id == Message.conversation_id)
        .join(User, User.id == Conversation.user_id)
        .where(Message.created_at >= since)
        .order_by(Message.conversation_id, Message.id)
    )
    if course_id is not None:
        query = query.where(Conversation.course_id == course_id)
    if students_only:
        query = query.where(User.role == UserRole.student)
    pairs, last_question = [], {}
    for message, cid in db.execute(query):
        if message.role == MessageRole.user:
            last_question[message.conversation_id] = message.content
        elif message.route is not None and message.conversation_id in last_question:
            pairs.append(Pair(last_question.pop(message.conversation_id), message, cid))
    return pairs


@dataclass
class Summary:
    total: int = 0
    by_route: dict[str, int] = field(default_factory=dict)
    avg_latency_ms: dict[str, int] = field(default_factory=dict)
    llm_calls: int = 0
    without_llm: int = 0
    llm_share: int | None = None  # % of questions that needed the LLM
    prompt_tokens: int = 0
    output_tokens: int = 0


def summarize(pairs: list[Pair]) -> Summary:
    s = Summary(total=len(pairs))
    latencies = defaultdict(list)
    counts = Counter()
    for p in pairs:
        route = p.answer.route.value
        counts[route] += 1
        if p.answer.latency_ms is not None:
            latencies[route].append(p.answer.latency_ms)
        s.prompt_tokens += p.answer.prompt_tokens or 0
        s.output_tokens += p.answer.output_tokens or 0
    s.by_route = {r.value: counts.get(r.value, 0) for r in Route}
    s.avg_latency_ms = {r: round(sum(v) / len(v)) for r, v in latencies.items()}
    s.llm_calls = counts.get(Route.llm.value, 0)
    s.without_llm = sum(counts.get(r.value, 0) for r in NO_LLM)
    s.llm_share = round(100 * s.llm_calls / s.total) if s.total else None
    return s


def per_day(pairs: list[Pair], days: int) -> list[dict]:
    """Questions and LLM calls per local (Ulaanbaatar) day, oldest first, no gaps."""
    today = datetime.now(LOCAL_TZ).date()
    rows = {today - timedelta(days=i): {"total": 0, "llm": 0} for i in range(days)}
    for p in pairs:
        day = p.answer.created_at.astimezone(LOCAL_TZ).date()
        if day in rows:
            rows[day]["total"] += 1
            rows[day]["llm"] += p.answer.route == Route.llm
    return [{"date": d.isoformat(), **v} for d, v in sorted(rows.items())]


def top_questions(pairs: list[Pair], limit: int = 10) -> list[dict]:
    groups: dict[str, list[Pair]] = defaultdict(list)
    for p in pairs:
        groups[normalize(p.question)].append(p)
    ranked = sorted(groups.values(), key=lambda g: (-len(g), -g[-1].answer.id))[:limit]
    return [
        {
            "question": g[-1].question,
            "count": len(g),
            "routes": dict(Counter(p.answer.route.value for p in g)),
        }
        for g in ranked
    ]


def not_found_questions(pairs: list[Pair], limit: int = 15) -> list[dict]:
    """Questions the materials could not answer: candidates for new material or FAQ."""
    groups: dict[str, list[Pair]] = defaultdict(list)
    for p in pairs:
        if p.answer.route == Route.not_found:
            groups[normalize(p.question)].append(p)
    ranked = sorted(groups.values(), key=lambda g: (-len(g), -g[-1].answer.id))[:limit]
    return [
        {"question": g[-1].question, "count": len(g), "last_asked": g[-1].answer.created_at}
        for g in ranked
    ]


def faq_hits(db: Session, pairs: list[Pair], limit: int = 10) -> list[dict]:
    counts = Counter(p.answer.faq_item_id for p in pairs if p.answer.faq_item_id)
    if not counts:
        return []
    questions = dict(
        db.execute(select(FaqItem.id, FaqItem.question).where(FaqItem.id.in_(counts))).all()
    )
    return [
        {"faq_item_id": fid, "question": questions.get(fid, "(устгагдсан)"), "count": n}
        for fid, n in counts.most_common(limit)
    ]


def draft_usage(db: Session, since: datetime, course_id: int | None = None) -> dict:
    """One-time M4 draft jobs: how many, and their tokens."""
    query = select(
        func.count(GenerationJob.id),
        func.coalesce(func.sum(GenerationJob.prompt_tokens), 0),
        func.coalesce(func.sum(GenerationJob.output_tokens), 0),
    ).where(GenerationJob.created_at >= since)
    if course_id is not None:
        query = query.join(Material, Material.id == GenerationJob.material_id).where(
            Material.course_id == course_id
        )
    jobs, prompt, output = db.execute(query).one()
    return {"jobs": jobs, "prompt_tokens": prompt, "output_tokens": output}


def since_days(days: int) -> datetime:
    """Start of the window: midnight (local) `days - 1` days ago, so «7 days» includes today."""
    today = datetime.now(LOCAL_TZ).date()
    start = datetime.combine(today - timedelta(days=days - 1), datetime.min.time(), LOCAL_TZ)
    return start.astimezone(UTC)
