"""work kind, assignment material kind, optional lab dates

Revision ID: b8873799ea4e
Revises: cdff6c518f16
Create Date: 2026-12-12 01:01:11.822360

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b8873799ea4e"
down_revision: str | Sequence[str] | None = "cdff6c518f16"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


work_kind = sa.Enum("lab", "assignment", name="work_kind")


def upgrade() -> None:
    """Materials may be assignments (бие даалт); lab_assignments get a kind and may
    have no own open time (opens with its file) and no deadline. Every lab file that
    has no work item yet gets one, as new uploads now do."""
    # ADD VALUE can't run inside a transaction block on old PostgreSQL versions.
    with op.get_context().autocommit_block():
        op.execute("ALTER TYPE material_kind ADD VALUE IF NOT EXISTS 'assignment'")

    work_kind.create(op.get_bind(), checkfirst=True)
    op.add_column(
        "lab_assignments",
        sa.Column("kind", work_kind, nullable=False, server_default="lab"),
    )
    op.create_index("ix_lab_assignments_kind", "lab_assignments", ["kind"])
    op.alter_column("lab_assignments", "opens_at", nullable=True)
    op.alter_column("lab_assignments", "due_at", nullable=True)

    op.execute(
        """
        INSERT INTO lab_assignments
            (course_id, material_id, kind, title, week, max_score, opens_at, due_at,
             allow_late, created_by_id)
        SELECT m.course_id, m.id, 'lab',
               left(btrim(regexp_replace(
                   regexp_replace(m.filename, '\\.(pdf|docx)$', '', 'i'),
                   '[_[:space:]]+', ' ', 'g')), 200),
               m.week, 10, NULL, NULL, true, m.uploaded_by_id
        FROM materials m
        WHERE m.kind = 'lab'
          AND NOT EXISTS (SELECT 1 FROM lab_assignments a WHERE a.material_id = m.id)
        """
    )


def downgrade() -> None:
    """Work without dates gets them back; assignments become labs again (the enum
    value 'assignment' stays — PostgreSQL can't drop one)."""
    op.execute("UPDATE lab_assignments SET opens_at = now() WHERE opens_at IS NULL")
    op.execute(
        "UPDATE lab_assignments SET due_at = opens_at + interval '7 days' WHERE due_at IS NULL"
    )
    op.alter_column("lab_assignments", "due_at", nullable=False)
    op.alter_column("lab_assignments", "opens_at", nullable=False)
    op.drop_index("ix_lab_assignments_kind", table_name="lab_assignments")
    op.drop_column("lab_assignments", "kind")
    work_kind.drop(op.get_bind(), checkfirst=True)
    op.execute("UPDATE materials SET kind = 'lab' WHERE kind = 'assignment'")
