"""pg_trgm keyword search index

Revision ID: 95e8a1a67466
Revises: e8f505e6c87f
Create Date: 2026-11-27 02:54:51.458198

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "95e8a1a67466"
down_revision: str | Sequence[str] | None = "e8f505e6c87f"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    # Trigrams = 3-letter pieces of words; lets PostgreSQL find words in text even
    # with different endings or small spelling differences (keyword search, M3b).
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_chunks_text_trgm "
        "ON chunks USING gin (lower(text) gin_trgm_ops)"
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.execute("DROP INDEX IF EXISTS ix_chunks_text_trgm")
    op.execute("DROP EXTENSION IF EXISTS pg_trgm")
