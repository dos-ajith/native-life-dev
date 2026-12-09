"""add role upgraded and downgraded notifications

Revision ID: c1d7e3a9f5b2
Revises: b9f5d3a8e2c7
Create Date: 2026-12-09 19:00:00.000000

"""

from collections.abc import Sequence

from alembic import op

revision: str = "c1d7e3a9f5b2"
down_revision: str | Sequence[str] | None = "b9f5d3a8e2c7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.get_context().autocommit_block():
        op.execute("ALTER TYPE notification_type ADD VALUE IF NOT EXISTS 'role_upgraded'")
        op.execute("ALTER TYPE notification_type ADD VALUE IF NOT EXISTS 'role_downgraded'")


def downgrade() -> None:
    pass
