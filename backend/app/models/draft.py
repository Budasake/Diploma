"""
AI drafts (M4): content Gemini writes ONCE per material, for the teacher to review.

    teacher clicks «AI ноорог үүсгэх» → GenerationJob (running → done / failed)
        → Summary, GlossaryTerm, QuizQuestion rows with review_status = draft
        → teacher approves (maybe after editing) or rejects each one

Only `approved` rows are ever shown to students or used by the answer router's
`precomputed` step (and, in M5, by quizzes and flashcards). So one LLM call per
material is shared by every student — instead of one call per question.
"""

from datetime import datetime
from enum import StrEnum

from pgvector.sqlalchemy import Vector
from sqlalchemy import JSON, DateTime, Enum, ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base
from app.models.material import EMBEDDING_DIM, Material


class ReviewStatus(StrEnum):
    draft = "draft"  # written by the AI, not checked yet — hidden from students
    approved = "approved"  # checked by the teacher — students and the router use it
    rejected = "rejected"  # the teacher said no — kept only until the next generation


class JobStatus(StrEnum):
    running = "running"
    done = "done"
    failed = "failed"


def _enum(cls: type[StrEnum], name: str) -> Enum:
    return Enum(cls, name=name, values_callable=lambda e: [m.value for m in e])


class GenerationJob(Base):
    """One "write drafts for this material" run. Also the cost log (tokens) for the thesis."""

    __tablename__ = "generation_jobs"

    id: Mapped[int] = mapped_column(primary_key=True)
    material_id: Mapped[int] = mapped_column(
        ForeignKey("materials.id", ondelete="CASCADE"), index=True
    )
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    status: Mapped[JobStatus] = mapped_column(
        _enum(JobStatus, "job_status"), default=JobStatus.running
    )
    error: Mapped[str | None] = mapped_column(Text)
    llm_model: Mapped[str | None] = mapped_column(String(60))
    prompt_tokens: Mapped[int | None] = mapped_column(Integer)
    output_tokens: Mapped[int | None] = mapped_column(Integer)
    # How much of the material the AI saw (long files are sampled, see ai/drafts.py).
    pages_used: Mapped[int | None] = mapped_column(Integer)
    # What the run added vs. skipped as duplicates of existing items, e.g.
    # {"summary": "kept", "terms_added": 4, "terms_skipped": 2, "quiz_added": 3, "quiz_skipped": 1}.
    stats: Mapped[dict | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    material: Mapped[Material] = relationship()


class _Reviewed:
    """Columns every reviewable draft has."""

    review_status: Mapped[ReviewStatus] = mapped_column(
        _enum(ReviewStatus, "review_status"), default=ReviewStatus.draft, index=True
    )
    reviewed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Summary(_Reviewed, Base):
    __tablename__ = "summaries"

    id: Mapped[int] = mapped_column(primary_key=True)
    material_id: Mapped[int] = mapped_column(
        ForeignKey("materials.id", ondelete="CASCADE"), index=True
    )
    # Copied from the material (like chunks) so course pages filter without a join.
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), index=True)
    content: Mapped[str] = mapped_column(Text)

    material: Mapped[Material] = relationship()


class GlossaryTerm(_Reviewed, Base):
    __tablename__ = "glossary_terms"
    __table_args__ = (
        Index(
            "ix_glossary_terms_embedding",
            "embedding",
            postgresql_using="hnsw",
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    material_id: Mapped[int] = mapped_column(
        ForeignKey("materials.id", ondelete="CASCADE"), index=True
    )
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), index=True)
    term: Mapped[str] = mapped_column(String(200))
    definition: Mapped[str] = mapped_column(Text)
    page: Mapped[int | None] = mapped_column(Integer)  # where the term is explained (citation)
    # Meaning of the *term* — the router compares it with "X гэж юу вэ?" questions.
    embedding: Mapped[list[float]] = mapped_column(Vector(EMBEDDING_DIM))

    material: Mapped[Material] = relationship()


class QuizQuestion(_Reviewed, Base):
    __tablename__ = "quiz_questions"

    id: Mapped[int] = mapped_column(primary_key=True)
    material_id: Mapped[int] = mapped_column(
        ForeignKey("materials.id", ondelete="CASCADE"), index=True
    )
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), index=True)
    question: Mapped[str] = mapped_column(Text)
    options: Mapped[list[str]] = mapped_column(JSON)  # 4 answer choices
    # 0–3. Never sent to students before they answer (M5 grades on the server).
    correct_index: Mapped[int] = mapped_column(Integer)
    explanation: Mapped[str | None] = mapped_column(Text)
    page: Mapped[int | None] = mapped_column(Integer)

    material: Mapped[Material] = relationship()
