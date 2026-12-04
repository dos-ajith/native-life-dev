"""add deal holds

Revision ID: 7c3e9a1f5b28
Revises: e5a1c7f3b9d2
Create Date: 2026-12-03 12:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "7c3e9a1f5b28"
down_revision: str | Sequence[str] | None = "e5a1c7f3b9d2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NEW_ENUM_VALUES = (
    ("deal_status", "on_hold"),
    ("notification_type", "deal_held"),
    ("notification_type", "deal_hold_released"),
)
HOLD_PERMISSION = "deal.hold_any"
HOLD_PERMISSION_DESCRIPTION = "Put any deal on hold and release any hold"
NATIVE_ADMIN_SLUG = "native-admin"


def upgrade() -> None:
    op.create_table(
        "deal_holds",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "deal_id",
            sa.Uuid(),
            sa.ForeignKey("deals.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "held_by",
            sa.Uuid(),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("held_by_role", sa.String(100), nullable=False),
        sa.Column("reason", sa.String(500), nullable=False),
        sa.Column(
            "released_by",
            sa.Uuid(),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("released_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_deal_holds_deal_id", "deal_holds", ["deal_id"])
    op.execute(
        sa.text(
            "INSERT INTO permissions (id, name, description) "
            "VALUES (gen_random_uuid(), :name, :description) "
            "ON CONFLICT (name) DO NOTHING"
        ).bindparams(name=HOLD_PERMISSION, description=HOLD_PERMISSION_DESCRIPTION)
    )
    op.execute(
        sa.text(
            "INSERT INTO role_has_permissions (role_id, permission_id) "
            "SELECT roles.id, permissions.id FROM roles, permissions "
            "WHERE roles.slug = :slug AND permissions.name = :name "
            "ON CONFLICT DO NOTHING"
        ).bindparams(slug=NATIVE_ADMIN_SLUG, name=HOLD_PERMISSION)
    )
    with op.get_context().autocommit_block():
        for enum_name, value in NEW_ENUM_VALUES:
            op.execute(f"ALTER TYPE {enum_name} ADD VALUE IF NOT EXISTS '{value}'")


def downgrade() -> None:
    op.execute(
        sa.text("DELETE FROM permissions WHERE name = :name").bindparams(name=HOLD_PERMISSION)
    )
    op.drop_index("ix_deal_holds_deal_id", table_name="deal_holds")
    op.drop_table("deal_holds")
