"""Shapes of topic, quiz, flashcard and progress data (M5)."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class TopicOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    position: int


class TopicCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)

    @field_validator("title", mode="before")
    @classmethod
    def strip(cls, value):
        return value.strip() if isinstance(value, str) else value


class TopicUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    position: int | None = Field(default=None, ge=0)

    @field_validator("title", mode="before")
    @classmethod
    def strip(cls, value):
        return value.strip() if isinstance(value, str) else value


class MaterialTopicUpdate(BaseModel):
    topic_id: int | None  # None = remove from its topic


# ---------- quiz ----------


class QuizStart(BaseModel):
    topic_id: int | None = None
    size: int = Field(default=10, ge=1, le=30)


class QuizQuestionOut(BaseModel):
    """A question as the student sees it during the quiz — no correct answer."""

    id: int
    question: str
    options: list[str]


class PracticeQuestionOut(QuizQuestionOut):
    """The «check yourself» question under a chat answer — still no correct answer."""

    material_id: int
    filename: str
    page: int | None


class PracticeCheck(BaseModel):
    chosen_index: int = Field(ge=0, le=3)


class PracticeResult(BaseModel):
    correct: bool
    correct_index: int
    explanation: str | None
    material_id: int
    filename: str
    page: int | None


class QuizStartOut(BaseModel):
    attempt_id: int
    topic_id: int | None
    questions: list[QuizQuestionOut]


class QuizSubmit(BaseModel):
    # question id → chosen option (0–3), or None for "skipped"
    answers: dict[int, int | None]


class QuizResultItem(BaseModel):
    question_id: int
    question: str | None  # None if the question was deleted after the quiz started
    options: list[str]
    chosen_index: int | None
    correct_index: int | None
    is_correct: bool
    explanation: str | None
    material_id: int | None
    filename: str | None
    page: int | None


class QuizResult(BaseModel):
    attempt_id: int
    score: int
    total: int
    items: list[QuizResultItem]


class AttemptOut(BaseModel):
    id: int
    topic_id: int | None
    topic_title: str | None
    score: int
    total: int
    finished_at: datetime


# ---------- flashcards ----------


class FlashcardOut(BaseModel):
    term_id: int
    term: str
    definition: str
    material_id: int
    filename: str
    page: int | None
    box: int | None  # None = never seen


class FlashcardsOut(BaseModel):
    cards: list[FlashcardOut]
    due_count: int  # seen before and due now
    new_count: int  # never seen
    total: int  # approved terms in scope
    boxes: list[int]  # cards seen, per Leitner box 1…5


class FlashcardReviewIn(BaseModel):
    known: bool


class FlashcardReviewOut(BaseModel):
    term_id: int
    box: int
    next_review_at: datetime


# ---------- progress ----------


class TopicProgress(BaseModel):
    topic_id: int | None  # None = materials without a topic
    title: str
    term_count: int
    cards_seen: int
    mastered: int  # Leitner box 4–5
    due_now: int
    quiz_count: int  # approved questions
    attempts: int
    best_percent: int | None
    last_percent: int | None


class ProgressOut(BaseModel):
    topics: list[TopicProgress]
    total: TopicProgress  # the whole course


class StudentProgress(BaseModel):
    student_id: int
    full_name: str
    email: str
    attempts: int
    average_percent: int | None
    cards_seen: int
    mastered: int
    last_activity: datetime | None


class StudentsProgressOut(BaseModel):
    term_count: int
    quiz_count: int
    students: list[StudentProgress]
