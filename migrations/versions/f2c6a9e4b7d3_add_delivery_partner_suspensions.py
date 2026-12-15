"""add delivery partner suspensions

Revision ID: f2c6a9e4b7d3
Revises: e8b4d2a6f9c1
Create Date: 2026-12-15 23:59:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "f2c6a9e4b7d3"
down_revision: str | None = "e8b4d2a6f9c1"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TABLE = "delivery_partner_suspensions"
NOTIFICATION_TYPES = ("delivery_partner_suspended", "delivery_partner_reactivated")


def upgrade() -> None:
    with op.get_context().autocommit_block():
        for value in NOTIFICATION_TYPES:
            op.execute(f"ALTER TYPE notification_type ADD VALUE IF NOT EXISTS '{value}'")
    op.create_table(
        TABLE,
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("reason", sa.String(length=500), nullable=False),
        sa.Column("suspended_by_id", sa.Uuid(), nullable=True),
        sa.Column("reactivated_at", sa.DateTime(), nullable=True),
        sa.Column("reactivated_by_id", sa.Uuid(), nullable=True),
        sa.Column("reactivation_reason", sa.String(length=500), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["suspended_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["reactivated_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_delivery_partner_suspensions_user_id", TABLE, ["user_id"])
    op.create_index(
        "uq_delivery_partner_suspensions_active",
        TABLE,
        ["user_id"],
        unique=True,
        postgresql_where=sa.text("reactivated_at IS NULL"),
    )


def downgrade() -> None:
    op.drop_table(TABLE)
