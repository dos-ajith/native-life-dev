"""add deal participating business

Revision ID: f7b2d9c4a6e1
Revises: e4c8a1d7b3f6
Create Date: 2026-12-15 15:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "f7b2d9c4a6e1"
down_revision: str | None = "e4c8a1d7b3f6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NOTIFICATION_TYPES = ("deal_participation_accepted", "deal_stock_received")


def upgrade() -> None:
    with op.get_context().autocommit_block():
        for value in NOTIFICATION_TYPES:
            op.execute(f"ALTER TYPE notification_type ADD VALUE IF NOT EXISTS '{value}'")
    op.add_column("deals", sa.Column("participating_business_id", sa.Uuid(), nullable=True))
    op.add_column("deals", sa.Column("stock_received_at", sa.DateTime(), nullable=True))
    op.create_foreign_key(
        op.f("deals_participating_business_id_fkey"),
        "deals",
        "businesses",
        ["participating_business_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_deals_participating_business_id", "deals", ["participating_business_id"])


def downgrade() -> None:
    op.drop_index("ix_deals_participating_business_id", table_name="deals")
    op.drop_constraint(op.f("deals_participating_business_id_fkey"), "deals", type_="foreignkey")
    op.drop_column("deals", "stock_received_at")
    op.drop_column("deals", "participating_business_id")
