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
from app.models.lab import (
    MAX_SUBMISSION_FILES,
    LabAssignment,
    LabSubmission,
    LabSubmissionFile,
    SubmissionStatus,
    WorkKind,
)
from app.models.learning import FlashcardReview, QuizAnswer, QuizAttempt, Topic
from app.models.material import SEMESTER_WEEKS, Chunk, Material, MaterialKind, MaterialStatus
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
    "LabAssignment",
    "WorkKind",
    "LabSubmission",
    "LabSubmissionFile",
    "MAX_SUBMISSION_FILES",
    "SubmissionStatus",
    "Material",
    "MaterialKind",
    "SEMESTER_WEEKS",
    "MaterialStatus",
    "Organization",
    "OrganizationKind",
    "SystemSetting",
    "User",
    "UserRole",
]
