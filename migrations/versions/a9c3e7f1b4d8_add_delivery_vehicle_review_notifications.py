"""add delivery vehicle review notifications

Revision ID: a9c3e7f1b4d8
Revises: f4b8d2a6c9e1
Create Date: 2026-12-08 22:00:00.000000

"""

from collections.abc import Sequence

from alembic import op

revision: str = "a9c3e7f1b4d8"
down_revision: str | Sequence[str] | None = "f4b8d2a6c9e1"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NOTIFICATION_TYPES = (
    "delivery_vehicle_submitted",
    "delivery_vehicle_verified",
    "delivery_vehicle_rejected",
)


def upgrade() -> None:
    with op.get_context().autocommit_block():
        for value in NOTIFICATION_TYPES:
            op.execute(f"ALTER TYPE notification_type ADD VALUE IF NOT EXISTS '{value}'")


def downgrade() -> None:
    pass
