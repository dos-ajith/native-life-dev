"""add deal ready to publish and acceptance cancelled notification types

Revision ID: a3e9c5b1d8f2
Revises: f7b2d9c4a6e1
Create Date: 2026-12-15 17:00:00.000000

"""

from collections.abc import Sequence

from alembic import op

revision: str = "a3e9c5b1d8f2"
down_revision: str | None = "f7b2d9c4a6e1"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NOTIFICATION_TYPES = ("deal_ready_to_publish", "deal_acceptance_cancelled")


def upgrade() -> None:
    with op.get_context().autocommit_block():
        for value in NOTIFICATION_TYPES:
            op.execute(f"ALTER TYPE notification_type ADD VALUE IF NOT EXISTS '{value}'")


def downgrade() -> None:
    pass
