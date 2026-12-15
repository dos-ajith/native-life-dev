"""add deal joined and left notification types

Revision ID: a6c2e8f4b1d7
Revises: f3b7d1e9a5c8
Create Date: 2026-12-15 23:45:00.000000

"""

from collections.abc import Sequence

from alembic import op

revision: str = "a6c2e8f4b1d7"
down_revision: str | None = "f3b7d1e9a5c8"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NOTIFICATION_TYPES = ("deal_joined", "deal_left")


def upgrade() -> None:
    with op.get_context().autocommit_block():
        for value in NOTIFICATION_TYPES:
            op.execute(f"ALTER TYPE notification_type ADD VALUE IF NOT EXISTS '{value}'")


def downgrade() -> None:
    pass
