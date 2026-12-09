"""add delivery pickup confirmed notification

Revision ID: b9f5d3a8e2c7
Revises: a8e4c2f7d1b6
Create Date: 2026-12-09 18:00:00.000000

"""

from collections.abc import Sequence

from alembic import op

revision: str = "b9f5d3a8e2c7"
down_revision: str | Sequence[str] | None = "a8e4c2f7d1b6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.get_context().autocommit_block():
        op.execute(
            "ALTER TYPE notification_type ADD VALUE IF NOT EXISTS 'delivery_pickup_confirmed'"
        )


def downgrade() -> None:
    pass
