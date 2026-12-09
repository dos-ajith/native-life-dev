"""add delivery choice notifications

Revision ID: e3b8d1f6a2c4
Revises: d7a2c9e5f1b3
Create Date: 2026-12-09 12:00:00.000000

"""

from collections.abc import Sequence

from alembic import op

revision: str = "e3b8d1f6a2c4"
down_revision: str | Sequence[str] | None = "d7a2c9e5f1b3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NOTIFICATION_TYPES = (
    "delivery_cancelled_refund_due",
    "delivery_fee_refund_due",
    "delivery_self_pickup_chosen",
)


def upgrade() -> None:
    with op.get_context().autocommit_block():
        for value in NOTIFICATION_TYPES:
            op.execute(f"ALTER TYPE notification_type ADD VALUE IF NOT EXISTS '{value}'")


def downgrade() -> None:
    pass
