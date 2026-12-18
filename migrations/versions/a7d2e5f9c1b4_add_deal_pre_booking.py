"""add deal pre-booking

Revision ID: a7d2e5f9c1b4
Revises: f4b8d1c6a3e9
Create Date: 2026-12-17 21:40:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "a7d2e5f9c1b4"
down_revision: str | Sequence[str] | None = "f4b8d1c6a3e9"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "deals",
        sa.Column(
            "pre_booking_enabled", sa.Boolean(), server_default=sa.text("false"), nullable=False
        ),
    )


def downgrade() -> None:
    op.drop_column("deals", "pre_booking_enabled")
