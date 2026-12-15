"""add deal purchase mode

Revision ID: f3b7d1e9a5c8
Revises: e5a9c3d7f2b8
Create Date: 2026-12-15 23:30:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "f3b7d1e9a5c8"
down_revision: str | None = "e5a9c3d7f2b8"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

PURCHASE_MODE = postgresql.ENUM(
    "individual", "all_together", name="deal_purchase_mode", create_type=False
)


def upgrade() -> None:
    PURCHASE_MODE.create(op.get_bind())
    op.add_column(
        "deals",
        sa.Column("purchase_mode", PURCHASE_MODE, server_default="individual", nullable=False),
    )


def downgrade() -> None:
    op.drop_column("deals", "purchase_mode")
    PURCHASE_MODE.drop(op.get_bind())
