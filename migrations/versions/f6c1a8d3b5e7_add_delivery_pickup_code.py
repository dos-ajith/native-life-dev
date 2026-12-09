"""add delivery pickup code

Revision ID: f6c1a8d3b5e7
Revises: e3b8d1f6a2c4
Create Date: 2026-12-09 15:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "f6c1a8d3b5e7"
down_revision: str | Sequence[str] | None = "e3b8d1f6a2c4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.get_context().autocommit_block():
        op.execute("ALTER TYPE notification_type ADD VALUE IF NOT EXISTS 'delivery_picked_up'")
    op.add_column("delivery_requests", sa.Column("picked_up_at", sa.DateTime(), nullable=True))
    op.add_column(
        "delivery_requests",
        sa.Column("pickup_code_version", sa.SmallInteger(), server_default="0", nullable=False),
    )
    op.add_column(
        "delivery_requests",
        sa.Column("pickup_code_attempts", sa.SmallInteger(), server_default="0", nullable=False),
    )


def downgrade() -> None:
    op.drop_column("delivery_requests", "pickup_code_attempts")
    op.drop_column("delivery_requests", "pickup_code_version")
    op.drop_column("delivery_requests", "picked_up_at")
