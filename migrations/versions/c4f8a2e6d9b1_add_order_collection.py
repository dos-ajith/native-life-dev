"""add order collection

Revision ID: c4f8a2e6d9b1
Revises: b6d1f4a8c3e7
Create Date: 2026-12-15 21:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "c4f8a2e6d9b1"
down_revision: str | None = "b6d1f4a8c3e7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NOTIFICATION_TYPES = (
    "order_returning",
    "order_back_at_pickup",
    "represented_order_back_at_pickup",
    "order_collected",
    "order_handed_over",
    "returned_order_cancelled",
    "returned_order_refund_due",
)


def upgrade() -> None:
    with op.get_context().autocommit_block():
        for value in NOTIFICATION_TYPES:
            op.execute(f"ALTER TYPE notification_type ADD VALUE IF NOT EXISTS '{value}'")
    op.add_column("orders", sa.Column("returned_at", sa.DateTime(), nullable=True))
    op.add_column(
        "orders",
        sa.Column(
            "collection_otp_version", sa.SmallInteger(), server_default=sa.text("0"), nullable=False
        ),
    )
    op.add_column(
        "orders",
        sa.Column(
            "collection_otp_attempts",
            sa.SmallInteger(),
            server_default=sa.text("0"),
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_column("orders", "collection_otp_attempts")
    op.drop_column("orders", "collection_otp_version")
    op.drop_column("orders", "returned_at")
