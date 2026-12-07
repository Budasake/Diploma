"""organizations and user organization

Users pick their school / university / company from an admin-managed list at
sign-up. Existing users get NULL (the admin can set it on the Users page). One
organization is seeded so sign-up works right after upgrading.

Revision ID: 4b8fe7e91091
Revises: 880f40a9d998
Create Date: 2026-12-08 00:45:19.962601

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "4b8fe7e91091"
down_revision: str | Sequence[str] | None = "880f40a9d998"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

FK_NAME = "users_organization_id_fkey"


def upgrade() -> None:
    op.create_table(
        "organizations",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column(
            "kind",
            sa.Enum("university", "school", "company", "other", name="organization_kind"),
            nullable=False,
        ),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    op.add_column("users", sa.Column("organization_id", sa.Integer(), nullable=True))
    op.create_index(op.f("ix_users_organization_id"), "users", ["organization_id"], unique=False)
    op.create_foreign_key(
        FK_NAME, "users", "organizations", ["organization_id"], ["id"], ondelete="SET NULL"
    )
    op.execute(
        "INSERT INTO organizations (name, kind, is_active) "
        "VALUES ('Шинжлэх Ухаан, Технологийн Их Сургууль (ШУТИС)', 'university', true)"
    )


def downgrade() -> None:
    op.drop_constraint(FK_NAME, "users", type_="foreignkey")
    op.drop_index(op.f("ix_users_organization_id"), table_name="users")
    op.drop_column("users", "organization_id")
    op.drop_table("organizations")
    op.execute("DROP TYPE IF EXISTS organization_kind")
