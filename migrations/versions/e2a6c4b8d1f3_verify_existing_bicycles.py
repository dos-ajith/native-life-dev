"""verify existing bicycles

Revision ID: e2a6c4b8d1f3
Revises: d5e1b8c3a7f9
Create Date: 2026-12-09 18:00:00.000000

"""

from collections.abc import Sequence

from alembic import op

revision: str = "e2a6c4b8d1f3"
down_revision: str | None = "d5e1b8c3a7f9"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        "UPDATE delivery_vehicles "
        "SET verification_status = 'verified', rejection_reason = NULL "
        "WHERE vehicle_type = 'bicycle' AND verification_status <> 'verified'"
    )


def downgrade() -> None:
    pass
