"""
Search inside one course — by meaning, by keywords, and both together (hybrid).

- **Meaning (vector) search:** the question is turned into a vector and pgvector
  finds the stored vectors pointing in the most similar direction (cosine distance,
  the `<=>` operator, HNSW index). similarity = 1 - distance: 1.0 = same meaning.
- **Keyword search:** the important words of the question are looked up in the
  text with PostgreSQL trigrams (pg_trgm `word_similarity`), which tolerates word
  endings («хэсэгчлэл» / «хэсэгчлэлийн») and small spelling differences. Rare words
  count more than common ones (the idea behind BM25 / IDF): «стек» says more than «санах».
- **Hybrid:** the two scores are combined: alpha × meaning + (1 − alpha) × keyword
  (keyword scores scaled so the best one is 1.0). Rank-based merging (RRF) was tried
  first but favoured passages that were mediocre in both lists — see docs/PLAN.md.

Why hybrid: meaning search alone missed exact slide titles («Гадаад хэсэгчлэл») and
was crowded out by a big English textbook; measured in docs/PLAN.md (M3b).
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass

from sqlalchemy import and_, select, text
from sqlalchemy.orm import Session

from app.ai import embeddings
from app.models import Chunk, FaqItem, Material, MaterialKind, MaterialStatus

# Which material types a search may use (None = all of them).
Kinds = Sequence[MaterialKind] | None


@dataclass
class FaqHit:
    item: FaqItem
    similarity: float


@dataclass
class ChunkHit:
    chunk: Chunk
    filename: str
    similarity: float  # meaning (vector) similarity — the gate and the UI use this
    keyword_score: float = 0.0  # 0 = no question keyword found in this passage


def embed_query(text: str) -> list[float]:
    return embeddings.embed_texts([text])[0]


def search_faq(db: Session, course_id: int, vector: list[float], limit: int = 3) -> list[FaqHit]:
    distance = FaqItem.embedding.cosine_distance(vector)
    rows = db.execute(
        select(FaqItem, distance)
        .where(FaqItem.course_id == course_id)
        .order_by(distance)
        .limit(limit)
    )
    return [FaqHit(item, round(1 - float(d), 4)) for item, d in rows]


def _usable(include_hidden: bool, kinds: Kinds = None):
    """Which files search may use: only published ones (students, chat), or every
    ready file (the teacher's test search, the retrieval evaluation). `kinds` limits
    it to the chat category the student picked (book / lecture / lab)."""
    usable = Material.status == MaterialStatus.ready if include_hidden else Material.visible()
    return usable if not kinds else and_(usable, Material.kind.in_(kinds))


def search_chunks(
    db: Session,
    course_id: int,
    vector: list[float],
    limit: int = 5,
    include_hidden: bool = False,
    kinds: Kinds = None,
) -> list[ChunkHit]:
    distance = Chunk.embedding.cosine_distance(vector)
    rows = db.execute(
        select(Chunk, Material.filename, distance)
        .join(Material, Material.id == Chunk.material_id)
        .where(Chunk.course_id == course_id, _usable(include_hidden, kinds))
        .order_by(distance)
        .limit(limit)
    )
    return [ChunkHit(chunk, filename, round(1 - float(d), 4)) for chunk, filename, d in rows]


# ---------- keyword search ----------

# Question words that carry no topic: «юу», «гэж», «вэ», «хэрхэн» … (and English ones).
_STOPWORDS = set(
    """
    вэ бэ юу юуг юун юунд юугаар юугаараа юм гэж гэдэг гэх гэнэ нь ба болон бол буюу эсвэл мөн
    ч л уу үү хэрхэн яаж ямар хэдэн хэд хэн хэнд хаана хаашаа хэзээ яагаад байна байдаг байх
    байгаа энэ тэр эдгээр тэдгээр тухай дээр доор хийх хийдэг хийгддэг болох болдог авах өгөх
    үзэх үздэг тайлбарла тайлбарлана тайлбарлах уу ялгаа ялгаатай хоорондын
    what which who how why when where is are the a an of to in on for and or with does do
    """.split()
)
_WORD = re.compile(r"[^\W\d_]+", re.UNICODE)
KEYWORD_MATCH = 0.6  # trigram word_similarity needed to count as "the word is there"


def extract_keywords(question: str, limit: int = 8) -> list[str]:
    words: list[str] = []
    for word in _WORD.findall(question.lower()):
        if len(word) >= 3 and word not in _STOPWORDS and word not in words:
            words.append(word)
    return words[:limit]


def search_keywords(
    db: Session,
    course_id: int,
    words: list[str],
    limit: int = 30,
    include_hidden: bool = False,
    kinds: Kinds = None,
) -> dict[int, float]:
    """chunk id → keyword score: Σ over matched words of (match strength × rarity)."""
    if not words:
        return {}
    # `w <% text` = "word w appears in text with word_similarity ≥ threshold"; written
    # this way PostgreSQL can use the trigram index (ix_chunks_text_trgm): ~15 ms
    # instead of ~700 ms for comparing every passage one by one.
    db.execute(
        text("SELECT set_config('pg_trgm.word_similarity_threshold', :match, true)"),
        {"match": str(KEYWORD_MATCH)},
    )
    published = "" if include_hidden else "AND m.published_at <= now()"
    if kinds:
        published += " AND m.kind::text = ANY(CAST(:kinds AS text[]))"
    rows = db.execute(
        text(
            f"""
            WITH hits AS (
                SELECT w, ch.id, word_similarity(w, lower(ch.text)) AS s
                FROM unnest(CAST(:words AS text[])) AS w
                JOIN chunks ch ON w <% lower(ch.text)
                JOIN materials m ON m.id = ch.material_id
                WHERE ch.course_id = :course AND m.status = 'ready' {published}
            ),
            df AS (SELECT w, count(*) AS df FROM hits GROUP BY w),
            n AS (SELECT count(*) AS n FROM chunks WHERE course_id = :course)
            SELECT hits.id, sum(hits.s * ln(((SELECT n FROM n) + 1.0) / (df.df + 0.5)))
            FROM hits JOIN df USING (w)
            GROUP BY hits.id
            ORDER BY 2 DESC
            LIMIT :limit
            """
        ),
        {
            "course": course_id,
            "words": words,
            "limit": limit,
            "kinds": [k.value for k in kinds or ()],
        },
    )
    return {chunk_id: float(score) for chunk_id, score in rows}


# ---------- hybrid ----------

HYBRID_ALPHA = 0.5  # weight of meaning vs keywords; measured in docs/PLAN.md (M3b)
_POOL = 30  # candidates each method contributes before merging


@dataclass
class HybridResult:
    hits: list[ChunkHit]
    # Best *meaning* similarity among all candidates (not only the returned hits):
    # the router's "is anything relevant?" gate uses this.
    best_similarity: float


def search_hybrid(
    db: Session,
    course_id: int,
    question: str,
    vector: list[float],
    limit: int = 5,
    alpha: float | None = None,
    include_hidden: bool = False,
    kinds: Kinds = None,
) -> HybridResult:
    """Merge meaning and keyword search by score:

        final = alpha × meaning similarity + (1 − alpha) × keyword score / best keyword score

    A passage that contains the question's (rare) words gets a big boost; among
    passages with equal keyword scores, meaning decides. With no keywords at all,
    this is plain meaning search.
    """
    alpha = HYBRID_ALPHA if alpha is None else alpha
    by_meaning = {
        h.chunk.id: h
        for h in search_chunks(
            db, course_id, vector, limit=_POOL, include_hidden=include_hidden, kinds=kinds
        )
    }
    by_keyword = search_keywords(
        db,
        course_id,
        extract_keywords(question),
        limit=_POOL,
        include_hidden=include_hidden,
        kinds=kinds,
    )

    # Passages found only by keyword still need their meaning similarity.
    missing = [i for i in by_keyword if i not in by_meaning]
    if missing:
        distance = Chunk.embedding.cosine_distance(vector)
        for chunk, filename, d in db.execute(
            select(Chunk, Material.filename, distance)
            .join(Material, Material.id == Chunk.material_id)
            .where(Chunk.id.in_(missing))
        ):
            by_meaning[chunk.id] = ChunkHit(chunk, filename, round(1 - float(d), 4))

    best_keyword = max(by_keyword.values(), default=0.0) or 1.0

    def score(hit: ChunkHit) -> float:
        keyword = by_keyword.get(hit.chunk.id, 0.0) / best_keyword
        return alpha * hit.similarity + (1 - alpha) * keyword

    results = sorted(by_meaning.values(), key=score, reverse=True)[:limit]
    for hit in results:
        hit.keyword_score = round(by_keyword.get(hit.chunk.id, 0.0), 3)
    best = max((h.similarity for h in by_meaning.values()), default=0.0)
    return HybridResult(results, best)
