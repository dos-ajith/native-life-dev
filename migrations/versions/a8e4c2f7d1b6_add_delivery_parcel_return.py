"""add delivery parcel return

Revision ID: a8e4c2f7d1b6
Revises: f6c1a8d3b5e7
Create Date: 2026-12-09 17:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "a8e4c2f7d1b6"
down_revision: str | Sequence[str] | None = "f6c1a8d3b5e7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.get_context().autocommit_block():
        op.execute("ALTER TYPE notification_type ADD VALUE IF NOT EXISTS 'delivery_parcel_returned'")
    op.add_column("delivery_requests", sa.Column("returned_at", sa.DateTime(), nullable=True))


def downgrade() -> None:
    op.drop_column("delivery_requests", "returned_at")
