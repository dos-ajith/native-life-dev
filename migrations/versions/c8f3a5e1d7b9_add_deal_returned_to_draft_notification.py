"""add deal returned to draft notification

Revision ID: c8f3a5e1d7b9
Revises: b6e2d8f4a1c7
Create Date: 2026-12-08 14:00:00.000000

"""

from collections.abc import Sequence

from alembic import op

revision: str = "c8f3a5e1d7b9"
down_revision: str | Sequence[str] | None = "b6e2d8f4a1c7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.get_context().autocommit_block():
        op.execute("ALTER TYPE notification_type ADD VALUE IF NOT EXISTS 'deal_returned_to_draft'")


def downgrade() -> None:
    pass
