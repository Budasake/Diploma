"""
Graded work — lab work (Лаборатори) and assignments (Бие даалт). The teacher uploads
the task file as a material of kind "lab" / "assignment" and a work item is made
from it at once (title = file name, opens with the file, deadline optional). Students
hand in a file, the AI checks it (a review only the teacher sees), and the teacher
returns a grade and feedback to the student.
"""

from datetime import datetime
from enum import StrEnum

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    and_,
    func,
    or_,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base
from app.models.material import Material
from app.models.user import User


class SubmissionStatus(StrEnum):
    submitted = "submitted"  # file saved, AI review waiting / running
    ai_reviewed = "ai_reviewed"  # AI review ready for the teacher
    ai_failed = "ai_failed"  # AI could not review it (see ai_error); the teacher grades by hand
    returned = "returned"  # the teacher graded it and the student sees the result


class WorkKind(StrEnum):
    lab = "lab"  # Лабораторийн ажил
    assignment = "assignment"  # Бие даалт


class LabAssignment(Base):
    __tablename__ = "lab_assignments"

    id: Mapped[int] = mapped_column(primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), index=True)
    kind: Mapped[WorkKind] = mapped_column(
        Enum(WorkKind, name="work_kind", values_callable=lambda e: [m.value for m in e]),
        default=WorkKind.lab,
        server_default=WorkKind.lab.value,
        index=True,
    )
    # The task file (a material of kind "lab" / "assignment"). Work made from an
    # upload has opens_at NULL and opens together with this file.
    material_id: Mapped[int | None] = mapped_column(
        ForeignKey("materials.id", ondelete="SET NULL"), index=True
    )
    title: Mapped[str] = mapped_column(String(200))
    instructions: Mapped[str | None] = mapped_column(Text)  # what to do / how it is graded
    week: Mapped[int | None] = mapped_column(Integer)
    max_score: Mapped[int] = mapped_column(Integer, default=10)
    # Students see the work from opens_at (NULL = when its file is published);
    # hand-ins after due_at are marked late (or refused when allow_late is off).
    # due_at NULL = no deadline.
    opens_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    allow_late: Mapped[bool] = mapped_column(Boolean, default=True)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    material: Mapped[Material | None] = relationship()
    submissions: Mapped[list["LabSubmission"]] = relationship(
        back_populates="assignment", cascade="all, delete-orphan", passive_deletes=True
    )

    def open_at(self) -> datetime | None:
        """When students can see it: its own opens_at, else when its file opens."""
        if self.opens_at is not None:
            return self.opens_at
        return self.material.published_at if self.material is not None else None

    def is_open(self, now: datetime) -> bool:
        at = self.open_at()
        return at is not None and at <= now

    @classmethod
    def open_filter(cls, now: datetime):
        """SQL condition for "students can see it" — needs an outer join to Material."""
        return or_(
            cls.opens_at <= now,
            and_(cls.opens_at.is_(None), Material.published_at <= now),
        )


class LabSubmission(Base):
    __tablename__ = "lab_submissions"
    __table_args__ = (UniqueConstraint("assignment_id", "student_id"),)  # one (latest) per student

    id: Mapped[int] = mapped_column(primary_key=True)
    assignment_id: Mapped[int] = mapped_column(
        ForeignKey("lab_assignments.id", ondelete="CASCADE"), index=True
    )
    student_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)

    note: Mapped[str | None] = mapped_column(Text)  # the student's comment
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    is_late: Mapped[bool] = mapped_column(Boolean, default=False)
    attempt: Mapped[int] = mapped_column(Integer, default=1)  # resubmissions count up

    status: Mapped[SubmissionStatus] = mapped_column(
        Enum(
            SubmissionStatus,
            name="submission_status",
            values_callable=lambda e: [m.value for m in e],
        ),
        default=SubmissionStatus.submitted,
    )
    # AI review — teacher only. {"score", "summary", "strengths", "issues", "suggestions"}
    ai_score: Mapped[float | None] = mapped_column(Float)
    ai_review: Mapped[dict | None] = mapped_column(JSON)
    ai_error: Mapped[str | None] = mapped_column(Text)
    ai_model: Mapped[str | None] = mapped_column(String(100))
    ai_prompt_tokens: Mapped[int | None] = mapped_column(Integer)
    ai_output_tokens: Mapped[int | None] = mapped_column(Integer)
    ai_reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # The teacher's grade — what the student sees once returned.
    score: Mapped[float | None] = mapped_column(Float)
    feedback: Mapped[str | None] = mapped_column(Text)
    graded_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    returned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    assignment: Mapped[LabAssignment] = relationship(back_populates="submissions")
    student: Mapped[User] = relationship(foreign_keys=[student_id])
    # The handed-in files (1…MAX_SUBMISSION_FILES): a report and/or source code.
    files: Mapped[list["LabSubmissionFile"]] = relationship(
        back_populates="submission",
        order_by="LabSubmissionFile.position",
        cascade="all, delete-orphan",
    )


MAX_SUBMISSION_FILES = 3


class LabSubmissionFile(Base):
    """One file of a hand-in: PDF / DOCX, or a source-code / text file."""

    __tablename__ = "lab_submission_files"

    id: Mapped[int] = mapped_column(primary_key=True)
    submission_id: Mapped[int] = mapped_column(
        ForeignKey("lab_submissions.id", ondelete="CASCADE"), index=True
    )
    position: Mapped[int] = mapped_column(Integer, default=0)  # order the student chose
    filename: Mapped[str] = mapped_column(String(255))
    stored_name: Mapped[str] = mapped_column(String(100), unique=True)  # key in file storage
    file_type: Mapped[str] = mapped_column(String(10))  # extension: pdf, docx, py, cpp …
    size_bytes: Mapped[int] = mapped_column(BigInteger)

    submission: Mapped[LabSubmission] = relationship(back_populates="files")
