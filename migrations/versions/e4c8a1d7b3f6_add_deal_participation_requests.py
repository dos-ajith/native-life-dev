"""add deal participation requests

Revision ID: e4c8a1d7b3f6
Revises: b7e3a9d5c2f4
Create Date: 2026-12-15 11:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "e4c8a1d7b3f6"
down_revision: str | None = "b7e3a9d5c2f4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NOTIFICATION_TYPES = (
    "deal_participation_requested",
    "deal_participation_escalated",
    "deal_no_business_accepted",
)


def upgrade() -> None:
    with op.get_context().autocommit_block():
        op.execute("ALTER TYPE offer_kind ADD VALUE IF NOT EXISTS 'deal_participation'")
        for value in NOTIFICATION_TYPES:
            op.execute(f"ALTER TYPE notification_type ADD VALUE IF NOT EXISTS '{value}'")
    op.add_column("offers", sa.Column("business_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        op.f("offers_business_id_fkey"),
        "offers",
        "businesses",
        ["business_id"],
        ["id"],
        ondelete="CASCADE",
    )


def downgrade() -> None:
    op.drop_constraint(op.f("offers_business_id_fkey"), "offers", type_="foreignkey")
    op.drop_column("offers", "business_id")
