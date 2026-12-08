"""create escalations

Revision ID: a3d7f9c2e6b4
Revises: f2b6d4a8c1e3
Create Date: 2026-12-07 22:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "a3d7f9c2e6b4"
down_revision: str | Sequence[str] | None = "f2b6d4a8c1e3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

offer_kind = postgresql.ENUM(name="offer_kind", create_type=False)


def upgrade() -> None:
    with op.get_context().autocommit_block():
        op.execute(
            "ALTER TYPE notification_type ADD VALUE IF NOT EXISTS 'deal_publication_escalated'"
        )
    op.create_table(
        "escalations",
        sa.Column("kind", offer_kind, nullable=False),
        sa.Column("subject_id", sa.Uuid(), nullable=False),
        sa.Column("village_id", sa.Uuid(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["village_id"], ["gis_villages.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("escalations")
