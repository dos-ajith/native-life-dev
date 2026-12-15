"""add escalation resolution

Revision ID: c3f8a5d1e7b2
Revises: a6c2e8f4b1d7
Create Date: 2026-12-15 23:55:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "c3f8a5d1e7b2"
down_revision: str | None = "a6c2e8f4b1d7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NOTIFICATION_TYPES = ("delivery_run_escalated", "deal_resubmitted_by_admin")
RESOLUTION = postgresql.ENUM("accepted", "closed", name="escalation_resolution", create_type=False)


def upgrade() -> None:
    with op.get_context().autocommit_block():
        for value in NOTIFICATION_TYPES:
            op.execute(f"ALTER TYPE notification_type ADD VALUE IF NOT EXISTS '{value}'")
    RESOLUTION.create(op.get_bind(), checkfirst=True)
    op.add_column("escalations", sa.Column("resolution", RESOLUTION, nullable=True))
    op.add_column("escalations", sa.Column("resolved_at", sa.DateTime(), nullable=True))
    op.add_column("escalations", sa.Column("resolved_by_id", sa.Uuid(), nullable=True))
    op.add_column("escalations", sa.Column("resolution_note", sa.Text(), nullable=True))
    op.create_foreign_key(
        "escalations_resolved_by_id_fkey",
        "escalations",
        "users",
        ["resolved_by_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    op.drop_constraint("escalations_resolved_by_id_fkey", "escalations", type_="foreignkey")
    op.drop_column("escalations", "resolution_note")
    op.drop_column("escalations", "resolved_by_id")
    op.drop_column("escalations", "resolved_at")
    op.drop_column("escalations", "resolution")
    RESOLUTION.drop(op.get_bind(), checkfirst=True)
