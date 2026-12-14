"""add delivery waiting for partner notification type

Revision ID: b7e3a9d5c2f4
Revises: a4d8e2c6f1b9
Create Date: 2026-12-14 15:00:00.000000

"""

from collections.abc import Sequence

from alembic import op

revision: str = "b7e3a9d5c2f4"
down_revision: str | None = "a4d8e2c6f1b9"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.get_context().autocommit_block():
        op.execute(
            "ALTER TYPE notification_type ADD VALUE IF NOT EXISTS 'delivery_waiting_for_partner'"
        )


def downgrade() -> None:
    pass
