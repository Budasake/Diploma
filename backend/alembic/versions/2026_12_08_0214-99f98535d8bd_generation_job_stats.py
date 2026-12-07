"""generation job stats

Generating drafts again now only adds new items (no second summary, duplicate terms and
questions skipped); generation_jobs.stats records what was added and skipped.

Revision ID: 99f98535d8bd
Revises: 4b8fe7e91091
Create Date: 2026-12-08 02:14:09.066967

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "99f98535d8bd"
down_revision: str | Sequence[str] | None = "4b8fe7e91091"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("generation_jobs", sa.Column("stats", sa.JSON(), nullable=True))


def downgrade() -> None:
    op.drop_column("generation_jobs", "stats")
