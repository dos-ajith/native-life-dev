"""add business location required notification

Revision ID: d4a7c2e9b1f3
Revises: 9efa46940f5f
Create Date: 2026-12-11 10:00:00.000000

"""

from collections.abc import Sequence

from alembic import op

revision: str = "d4a7c2e9b1f3"
down_revision: str | None = "9efa46940f5f"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.get_context().autocommit_block():
        op.execute(
            "ALTER TYPE notification_type ADD VALUE IF NOT EXISTS 'business_location_required'"
        )


def downgrade() -> None:
    op.execute("DELETE FROM notifications WHERE type::text = 'business_location_required'")
