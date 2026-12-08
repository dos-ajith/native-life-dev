"""add deal in review status

Revision ID: d4a9f6b2e8c1
Revises: c8f3a5e1d7b9
Create Date: 2026-12-08 18:00:00.000000

"""

from collections.abc import Sequence

from alembic import op

revision: str = "d4a9f6b2e8c1"
down_revision: str | Sequence[str] | None = "c8f3a5e1d7b9"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.get_context().autocommit_block():
        op.execute(
            "ALTER TYPE deal_status ADD VALUE IF NOT EXISTS 'in_review' AFTER 'pending_acceptance'"
        )


def downgrade() -> None:
    pass
