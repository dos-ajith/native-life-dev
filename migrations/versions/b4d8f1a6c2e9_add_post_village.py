"""add post village

Revision ID: b4d8f1a6c2e9
Revises: 7c3e9a1f5b28
Create Date: 2026-12-04 12:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "b4d8f1a6c2e9"
down_revision: str | Sequence[str] | None = "7c3e9a1f5b28"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

FOREIGN_KEY = "posts_village_id_fkey"


def upgrade() -> None:
    op.add_column("posts", sa.Column("village_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        FOREIGN_KEY, "posts", "gis_villages", ["village_id"], ["id"], ondelete="RESTRICT"
    )


def downgrade() -> None:
    op.drop_constraint(FOREIGN_KEY, "posts", type_="foreignkey")
    op.drop_column("posts", "village_id")
