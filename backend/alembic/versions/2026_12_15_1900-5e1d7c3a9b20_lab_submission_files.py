"""lab submission files: up to 3 files per hand-in (report and/or source code)

Revision ID: 5e1d7c3a9b20
Revises: b8873799ea4e
Create Date: 2026-12-15 19:00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "5e1d7c3a9b20"
down_revision: str | Sequence[str] | None = "b8873799ea4e"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """A hand-in's file moves to its own table, so one hand-in can carry several files."""
    op.create_table(
        "lab_submission_files",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("submission_id", sa.Integer(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("filename", sa.String(length=255), nullable=False),
        sa.Column("stored_name", sa.String(length=100), nullable=False),
        sa.Column("file_type", sa.String(length=10), nullable=False),
        sa.Column("size_bytes", sa.BigInteger(), nullable=False),
        sa.ForeignKeyConstraint(["submission_id"], ["lab_submissions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("stored_name"),
    )
    op.create_index(
        op.f("ix_lab_submission_files_submission_id"),
        "lab_submission_files",
        ["submission_id"],
        unique=False,
    )
    op.execute(
        "INSERT INTO lab_submission_files "
        "(submission_id, position, filename, stored_name, file_type, size_bytes) "
        "SELECT id, 0, filename, stored_name, file_type, size_bytes FROM lab_submissions"
    )
    op.drop_constraint("lab_submissions_stored_name_key", "lab_submissions", type_="unique")
    for column in ("filename", "stored_name", "file_type", "size_bytes"):
        op.drop_column("lab_submissions", column)


def downgrade() -> None:
    """Back to one file per hand-in: the first file is kept, the others are dropped."""
    op.add_column("lab_submissions", sa.Column("filename", sa.String(length=255)))
    op.add_column("lab_submissions", sa.Column("stored_name", sa.String(length=100)))
    op.add_column("lab_submissions", sa.Column("file_type", sa.String(length=10)))
    op.add_column("lab_submissions", sa.Column("size_bytes", sa.BigInteger()))
    op.execute(
        "UPDATE lab_submissions s SET filename = f.filename, stored_name = f.stored_name, "
        "file_type = f.file_type, size_bytes = f.size_bytes FROM ("
        "  SELECT DISTINCT ON (submission_id) * FROM lab_submission_files"
        "  ORDER BY submission_id, position, id"
        ") f WHERE f.submission_id = s.id"
    )
    op.execute("DELETE FROM lab_submissions WHERE stored_name IS NULL")
    for column in ("filename", "stored_name", "file_type", "size_bytes"):
        op.alter_column("lab_submissions", column, nullable=False)
    op.create_unique_constraint(
        "lab_submissions_stored_name_key", "lab_submissions", ["stored_name"]
    )
    op.drop_index(op.f("ix_lab_submission_files_submission_id"), table_name="lab_submission_files")
    op.drop_table("lab_submission_files")
