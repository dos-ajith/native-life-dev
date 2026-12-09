"""add route run offers

Revision ID: d5e1b8c3a7f9
Revises: c1d7e3a9f5b2
Create Date: 2026-12-09 21:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "d5e1b8c3a7f9"
down_revision: str | Sequence[str] | None = "c1d7e3a9f5b2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NOTIFICATION_TYPES = (
    "delivery_run_offered",
    "delivery_run_accepted",
    "delivery_run_not_accepted",
)
RUN_STATUSES = ("offering", "unassigned", "assigned", "running", "finished", "expired")


def upgrade() -> None:
    with op.get_context().autocommit_block():
        op.execute("ALTER TYPE offer_kind ADD VALUE IF NOT EXISTS 'route_run'")
        for value in NOTIFICATION_TYPES:
            op.execute(f"ALTER TYPE notification_type ADD VALUE IF NOT EXISTS '{value}'")
    status = postgresql.ENUM(*RUN_STATUSES, name="route_run_status")
    status.create(op.get_bind())
    op.add_column(
        "delivery_route_runs",
        sa.Column(
            "status",
            postgresql.ENUM(*RUN_STATUSES, name="route_run_status", create_type=False),
            nullable=True,
        ),
    )
    op.execute(
        "UPDATE delivery_route_runs SET status = "
        "CASE WHEN finished_at IS NULL THEN 'running' ELSE 'finished' END::route_run_status"
    )
    op.alter_column("delivery_route_runs", "status", nullable=False)
    op.alter_column("delivery_route_runs", "started_at", nullable=True)


def downgrade() -> None:
    pass
