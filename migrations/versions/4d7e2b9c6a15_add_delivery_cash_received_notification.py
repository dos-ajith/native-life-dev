"""add delivery cash received notification

Revision ID: 4d7e2b9c6a15
Revises: 38c2af387871
Create Date: 2026-11-30 17:00:00.000000

"""
from typing import Sequence, Union

from alembic import op


revision: str = '4d7e2b9c6a15'
down_revision: Union[str, Sequence[str], None] = '38c2af387871'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("ALTER TYPE notification_type ADD VALUE IF NOT EXISTS 'delivery_cash_received'")


def downgrade() -> None:
    pass
