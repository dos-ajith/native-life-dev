"""add who delivers a deal and the seller's route request

Revision ID: b3f7c1e9d5a2
Revises: a7d2e5f9c1b4
Create Date: 2026-12-17 22:40:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "b3f7c1e9d5a2"
down_revision: str | Sequence[str] | None = "a7d2e5f9c1b4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

DELIVERED_BY = postgresql.ENUM(
    "business", "deal_creator", "delivery_partner", name="deal_delivered_by", create_type=False
)


def upgrade() -> None:
    DELIVERED_BY.create(op.get_bind())
    op.add_column(
        "deals",
        sa.Column("delivered_by", DELIVERED_BY, server_default="business", nullable=False),
    )
    op.add_column(
        "deals",
        sa.Column("route_requested", sa.Boolean(), server_default=sa.text("false"), nullable=False),
    )
    op.execute("UPDATE deals SET route_requested = TRUE WHERE 'route' = ANY(delivery_options)")


def downgrade() -> None:
    op.drop_column("deals", "route_requested")
    op.drop_column("deals", "delivered_by")
    DELIVERED_BY.drop(op.get_bind())
