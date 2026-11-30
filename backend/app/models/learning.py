"""
Learning features (M5): topics, quizzes and flashcards — all built from content the
teacher approved in M4, so none of them calls the LLM.

- Topic: a group of materials («1-р долоо хоног: Хэлний ангилал»). Quizzes and flashcards
  can be limited to one topic; progress is shown per topic.
- QuizAttempt / QuizAnswer: a student's quiz. The questions are chosen at start; the
  right answers are only revealed after submitting (graded on the server).
- FlashcardReview: one student × one glossary term, with a Leitner box (1–5). Known →
  next box and a longer wait; not known → back to box 1.
"""

from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


class Topic(Base):
    __tablename__ = "topics"

    id: Mapped[int] = mapped_column(primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(200))
    position: Mapped[int] = mapped_column(Integer, default=0)  # order on the course page
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"

    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), index=True)
    # None = a quiz over the whole course.
    topic_id: Mapped[int | None] = mapped_column(ForeignKey("topics.id", ondelete="SET NULL"))
    # The questions picked at the start, in the order shown (ids of quiz_questions).
    question_ids: Mapped[list[int]] = mapped_column(JSON)
    score: Mapped[int | None] = mapped_column(Integer)  # set when submitted
    total: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    answers: Mapped[list["QuizAnswer"]] = relationship(
        back_populates="attempt", cascade="all, delete-orphan", passive_deletes=True
    )


class QuizAnswer(Base):
    __tablename__ = "quiz_answers"

    id: Mapped[int] = mapped_column(primary_key=True)
    attempt_id: Mapped[int] = mapped_column(
        ForeignKey("quiz_attempts.id", ondelete="CASCADE"), index=True
    )
    # If the teacher later deletes the question (e.g. its material), the score stays.
    question_id: Mapped[int | None] = mapped_column(
        ForeignKey("quiz_questions.id", ondelete="SET NULL"), index=True
    )
    chosen_index: Mapped[int | None] = mapped_column(Integer)  # None = skipped
    is_correct: Mapped[bool] = mapped_column(Boolean)

    attempt: Mapped[QuizAttempt] = relationship(back_populates="answers")


class FlashcardReview(Base):
    __tablename__ = "flashcard_reviews"
    __table_args__ = (UniqueConstraint("student_id", "term_id", name="uq_flashcard_student_term"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    term_id: Mapped[int] = mapped_column(
        ForeignKey("glossary_terms.id", ondelete="CASCADE"), index=True
    )
    box: Mapped[int] = mapped_column(Integer, default=1)  # Leitner box 1–5
    next_review_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    review_count: Mapped[int] = mapped_column(Integer, default=0)
    last_reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
