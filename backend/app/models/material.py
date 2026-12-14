"""
Course materials (files a teacher uploads) and their chunks (small pieces of text
with an embedding vector, used later to find the passages that answer a question).
"""

from datetime import UTC, datetime
from enum import StrEnum

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    JSON,
    BigInteger,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    and_,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base
from app.models.user import User

# Size of one embedding vector. Must match the embedding model (see app/ai/embeddings.py).
EMBEDDING_DIM = 384


class MaterialStatus(StrEnum):
    processing = "processing"  # uploaded, being read/split/embedded in the background
    ready = "ready"  # chunks are in the database, the AI can use this file
    no_text = "no_text"  # file has no readable text (e.g. a scanned PDF without OCR)
    failed = "failed"  # something went wrong; see `error`


class MaterialKind(StrEnum):
    """What the file is. Books are open to enrolled students at once; lectures, lab
    instructions and assignments stay hidden until the teacher opens them (usually
    week by week)."""

    book = "book"  # textbook / reference — always visible (published on upload)
    lecture = "lecture"
    lab = "lab"  # lab instructions (students hand in work under Лаборатори)
    assignment = "assignment"  # бие даалт — students hand in work under «Бие даалт»


SEMESTER_WEEKS = 16


class Material(Base):
    __tablename__ = "materials"

    id: Mapped[int] = mapped_column(primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), index=True)
    uploaded_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    # M5: the topic this file belongs to (None = not grouped yet).
    topic_id: Mapped[int | None] = mapped_column(
        ForeignKey("topics.id", ondelete="SET NULL"), index=True
    )

    kind: Mapped[MaterialKind] = mapped_column(
        Enum(MaterialKind, name="material_kind", values_callable=lambda e: [m.value for m in e]),
        default=MaterialKind.lecture,
        server_default=MaterialKind.lecture.value,
    )
    # Semester week 1–16 for lectures and labs (None = not placed in a week, e.g. books).
    week: Mapped[int | None] = mapped_column(Integer)

    # Name shown to people (the original file name) and where the file is stored on disk.
    filename: Mapped[str] = mapped_column(String(255))
    stored_name: Mapped[str] = mapped_column(String(100), unique=True)
    file_type: Mapped[str] = mapped_column(String(10))  # "pdf" or "docx"
    size_bytes: Mapped[int] = mapped_column(BigInteger)
    # SHA-256 of the file. Used to spot duplicate uploads and, later, to know when
    # cached answers built from an old version of the file must be thrown away.
    content_hash: Mapped[str] = mapped_column(String(64))

    status: Mapped[MaterialStatus] = mapped_column(
        Enum(
            MaterialStatus, name="material_status", values_callable=lambda e: [m.value for m in e]
        ),
        default=MaterialStatus.processing,
    )
    error: Mapped[str | None] = mapped_column(Text)
    page_count: Mapped[int | None] = mapped_column(Integer)
    chunk_count: Mapped[int] = mapped_column(Integer, default=0)
    # PDF pages whose text came from OCR (scanned images) — the teacher should check them.
    ocr_pages: Mapped[list[int] | None] = mapped_column(JSON)

    # When students can see the file. None = hidden (the default after upload, so the
    # teacher decides); a future time = scheduled, it "unlocks" then by itself. The AI
    # (chat, study, quizzes, flashcards) uses only visible files, so nothing leaks early.
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    uploaded_by: Mapped[User | None] = relationship()
    chunks: Mapped[list["Chunk"]] = relationship(
        back_populates="material", cascade="all, delete-orphan", passive_deletes=True
    )

    @classmethod
    def visible(cls):
        """SQL condition: ready and published by now — what students and the AI may use."""
        return and_(
            cls.status == MaterialStatus.ready,
            cls.published_at.is_not(None),
            cls.published_at <= func.now(),
        )

    def is_visible(self, now: datetime) -> bool:
        return (
            self.status == MaterialStatus.ready
            and self.published_at is not None
            and self.published_at <= now
        )

    @property
    def visible_now(self) -> bool:
        return self.is_visible(datetime.now(UTC))

    def __repr__(self) -> str:
        return f"<Material {self.id} {self.filename} {self.status}>"


class Chunk(Base):
    __tablename__ = "chunks"
    __table_args__ = (
        # HNSW index = fast "nearest vectors" search. vector_cosine_ops because we
        # compare meaning with cosine distance (the `<=>` operator in pgvector).
        Index(
            "ix_chunks_embedding",
            "embedding",
            postgresql_using="hnsw",
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
        # Trigram index for keyword search (needs the pg_trgm extension, migration 007).
        Index("ix_chunks_text_trgm", text("lower(text) gin_trgm_ops"), postgresql_using="gin"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    material_id: Mapped[int] = mapped_column(
        ForeignKey("materials.id", ondelete="CASCADE"), index=True
    )
    # Stored on the chunk too, so search can filter by course without a join.
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), index=True)
    position: Mapped[int] = mapped_column(Integer)  # 0, 1, 2 … order inside the file
    # Page number for PDFs (1-based) — this is what citations point to. None for DOCX.
    page: Mapped[int | None] = mapped_column(Integer)
    text: Mapped[str] = mapped_column(Text)
    embedding: Mapped[list[float]] = mapped_column(Vector(EMBEDDING_DIM))

    material: Mapped[Material] = relationship(back_populates="chunks")
