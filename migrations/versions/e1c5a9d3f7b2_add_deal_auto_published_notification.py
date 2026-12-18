"""add deal auto published notification type

Revision ID: e1c5a9d3f7b2
Revises: d6b2f8a4c1e7
Create Date: 2026-12-18 12:00:00.000000

"""

from collections.abc import Sequence

from alembic import op

revision: str = "e1c5a9d3f7b2"
down_revision: str | Sequence[str] | None = "d6b2f8a4c1e7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NOTIFICATION_TYPE = "deal_auto_published"


def upgrade() -> None:
    with op.get_context().autocommit_block():
        op.execute(f"ALTER TYPE notification_type ADD VALUE IF NOT EXISTS '{NOTIFICATION_TYPE}'")


def downgrade() -> None:
    pass
