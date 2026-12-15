"""add partner statement notification types

Revision ID: a7d3f1b9c5e2
Revises: f2c6a9e4b7d3
Create Date: 2026-12-16 00:30:00.000000

"""

from collections.abc import Sequence

from alembic import op

revision: str = "a7d3f1b9c5e2"
down_revision: str | None = "f2c6a9e4b7d3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NOTIFICATION_TYPES = ("partner_statement_payout", "partner_statement_to_pay")


def upgrade() -> None:
    with op.get_context().autocommit_block():
        for value in NOTIFICATION_TYPES:
            op.execute(f"ALTER TYPE notification_type ADD VALUE IF NOT EXISTS '{value}'")


def downgrade() -> None:
    pass
