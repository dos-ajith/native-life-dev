"""add refresh token revoked reason

Revision ID: e7b3f1a9c5d2
Revises: d4a7c2e9b1f3
Create Date: 2026-12-11 12:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "e7b3f1a9c5d2"
down_revision: str | None = "d4a7c2e9b1f3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "refresh_tokens", sa.Column("revoked_reason", sa.String(length=32), nullable=True)
    )


def downgrade() -> None:
    op.drop_column("refresh_tokens", "revoked_reason")
