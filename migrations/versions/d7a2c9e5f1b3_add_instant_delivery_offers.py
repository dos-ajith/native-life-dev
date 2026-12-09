"""add instant delivery offers

Revision ID: d7a2c9e5f1b3
Revises: b2f6d9a4c7e1
Create Date: 2026-12-09 10:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "d7a2c9e5f1b3"
down_revision: str | Sequence[str] | None = "b2f6d9a4c7e1"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NOTIFICATION_TYPES = (
    "delivery_offered",
    "delivery_partner_cancelled",
    "delivery_partner_cancelled_refund_due",
    "delivery_no_partner_escalated",
    "delivery_cancellation_escalated",
)


def upgrade() -> None:
    with op.get_context().autocommit_block():
        op.execute("ALTER TYPE offer_kind ADD VALUE IF NOT EXISTS 'instant_delivery'")
        for value in NOTIFICATION_TYPES:
            op.execute(f"ALTER TYPE notification_type ADD VALUE IF NOT EXISTS '{value}'")
    op.add_column(
        "delivery_requests", sa.Column("courier_cancelled_at", sa.DateTime(), nullable=True)
    )


def downgrade() -> None:
    op.drop_column("delivery_requests", "courier_cancelled_at")
