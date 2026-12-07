"""add order representative

Revision ID: e9a3c7f1b5d2
Revises: c4e8b2f6a9d3
Create Date: 2026-12-07 15:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "e9a3c7f1b5d2"
down_revision: str | Sequence[str] | None = "c4e8b2f6a9d3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NEW_NOTIFICATION_TYPES = (
    "order_representative_named",
    "delivery_started_with_representative",
    "represented_delivery_started",
    "represented_delivery_attempt_failed",
    "represented_delivery_delivered",
)


def upgrade() -> None:
    for value in NEW_NOTIFICATION_TYPES:
        op.execute(f"ALTER TYPE notification_type ADD VALUE IF NOT EXISTS '{value}'")
    op.add_column("orders", sa.Column("representative_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        "orders_representative_id_fkey",
        "orders",
        "users",
        ["representative_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_orders_representative_id", "orders", ["representative_id"])


def downgrade() -> None:
    op.drop_index("ix_orders_representative_id", table_name="orders")
    op.drop_constraint("orders_representative_id_fkey", "orders", type_="foreignkey")
    op.drop_column("orders", "representative_id")
