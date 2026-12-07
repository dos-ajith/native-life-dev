"""add deal pickup point

Revision ID: d2f7a9c4e1b8
Revises: b4d8f1a6c2e9
Create Date: 2026-12-04 18:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from geoalchemy2 import Geometry

revision: str = "d2f7a9c4e1b8"
down_revision: str | Sequence[str] | None = "b4d8f1a6c2e9"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "deals",
        sa.Column(
            "pickup_point",
            Geometry(geometry_type="POINT", srid=4326, spatial_index=False),
            nullable=True,
        ),
    )


def downgrade() -> None:
    op.drop_column("deals", "pickup_point")
