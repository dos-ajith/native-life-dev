"""add admin cash handover

Revision ID: a4d8e2c6f1b9
Revises: e7b3f1a9c5d2
Create Date: 2026-12-14 12:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "a4d8e2c6f1b9"
down_revision: str | None = "e7b3f1a9c5d2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

MARK_RECEIVED_PERMISSION = "delivery_cash.mark_received"
MARK_RECEIVED_PERMISSION_DESCRIPTION = (
    "Mark a delivery partner's COD cash as received on the Promoter's behalf"
)


def upgrade() -> None:
    op.add_column(
        "delivery_cash_handovers",
        sa.Column("recorded_by_id", sa.Uuid(), nullable=True),
    )
    op.add_column(
        "delivery_cash_handovers",
        sa.Column("record_reason", sa.Text(), nullable=True),
    )
    op.create_foreign_key(
        "delivery_cash_handovers_recorded_by_id_fkey",
        "delivery_cash_handovers",
        "users",
        ["recorded_by_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.execute(
        sa.text(
            "INSERT INTO permissions (id, name, description) "
            "VALUES (gen_random_uuid(), :name, :description) "
            "ON CONFLICT (name) DO NOTHING"
        ).bindparams(
            name=MARK_RECEIVED_PERMISSION, description=MARK_RECEIVED_PERMISSION_DESCRIPTION
        )
    )


def downgrade() -> None:
    op.execute(
        sa.text("DELETE FROM permissions WHERE name = :name").bindparams(
            name=MARK_RECEIVED_PERMISSION
        )
    )
    op.drop_constraint(
        "delivery_cash_handovers_recorded_by_id_fkey",
        "delivery_cash_handovers",
        type_="foreignkey",
    )
    op.drop_column("delivery_cash_handovers", "record_reason")
    op.drop_column("delivery_cash_handovers", "recorded_by_id")
