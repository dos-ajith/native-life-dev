"""add route run finish override

Revision ID: f3b9d2e7a4c1
Revises: e2a6c4b8d1f3
Create Date: 2026-12-10 11:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "f3b9d2e7a4c1"
down_revision: str | None = "e2a6c4b8d1f3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.get_context().autocommit_block():
        op.execute(
            "ALTER TYPE notification_type ADD VALUE IF NOT EXISTS 'delivery_run_finished_by_admin'"
        )
    op.add_column(
        "delivery_route_runs",
        sa.Column("finish_overridden_by_id", sa.Uuid(), nullable=True),
    )
    op.add_column(
        "delivery_route_runs",
        sa.Column("finish_override_reason", sa.Text(), nullable=True),
    )
    op.create_foreign_key(
        "delivery_route_runs_finish_overridden_by_id_fkey",
        "delivery_route_runs",
        "users",
        ["finish_overridden_by_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    op.drop_constraint(
        "delivery_route_runs_finish_overridden_by_id_fkey",
        "delivery_route_runs",
        type_="foreignkey",
    )
    op.drop_column("delivery_route_runs", "finish_override_reason")
    op.drop_column("delivery_route_runs", "finish_overridden_by_id")
