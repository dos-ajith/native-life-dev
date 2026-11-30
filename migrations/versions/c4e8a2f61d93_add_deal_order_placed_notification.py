"""add deal order placed notification type

Revision ID: c4e8a2f61d93
Revises: a7c3e9d15b42
Create Date: 2026-11-30 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op


revision: str = 'c4e8a2f61d93'
down_revision: Union[str, Sequence[str], None] = 'a7c3e9d15b42'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute("ALTER TYPE notification_type ADD VALUE IF NOT EXISTS 'deal_order_placed'")


def downgrade() -> None:
    """Downgrade schema."""
    pass
