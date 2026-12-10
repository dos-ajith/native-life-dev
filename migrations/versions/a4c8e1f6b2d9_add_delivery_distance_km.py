"""add delivery distance km

Revision ID: a4c8e1f6b2d9
Revises: f3b9d2e7a4c1
Create Date: 2026-12-10 13:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "a4c8e1f6b2d9"
down_revision: str | None = "f3b9d2e7a4c1"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "delivery_requests",
        sa.Column("distance_km", sa.Numeric(8, 2), nullable=True),
    )
    op.add_column(
        "delivery_route_runs",
        sa.Column("distance_km", sa.Numeric(8, 2), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("delivery_route_runs", "distance_km")
    op.drop_column("delivery_requests", "distance_km")
