"""All database tables. Import every model here so Alembic can see them."""

from app.models.calendar import CourseEvent, EventKind
from app.models.chat import CachedAnswer, Conversation, Message, MessageRole, Route
from app.models.course import Course, Enrollment
from app.models.draft import (
    GenerationJob,
    GlossaryTerm,
    JobStatus,
    QuizQuestion,
    ReviewStatus,
    Summary,
)
from app.models.faq import FaqItem
from app.models.learning import FlashcardReview, QuizAnswer, QuizAttempt, Topic
from app.models.material import Chunk, Material, MaterialStatus
from app.models.organization import Organization, OrganizationKind
from app.models.setting import SystemSetting
from app.models.user import User, UserRole

__all__ = [
    "CourseEvent",
    "EventKind",
    "CachedAnswer",
    "Conversation",
    "Message",
    "MessageRole",
    "Route",
    "Chunk",
    "Course",
    "Enrollment",
    "FaqItem",
    "FlashcardReview",
    "QuizAnswer",
    "QuizAttempt",
    "Topic",
    "GenerationJob",
    "GlossaryTerm",
    "JobStatus",
    "QuizQuestion",
    "ReviewStatus",
    "Summary",
    "Material",
    "MaterialStatus",
    "Organization",
    "OrganizationKind",
    "SystemSetting",
    "User",
    "UserRole",
]
