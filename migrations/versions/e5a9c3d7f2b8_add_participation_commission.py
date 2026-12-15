"""add participation commission

Revision ID: e5a9c3d7f2b8
Revises: d8b3e5f1a7c4
Create Date: 2026-12-15 23:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "e5a9c3d7f2b8"
down_revision: str | None = "d8b3e5f1a7c4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.get_context().autocommit_block():
        op.execute(
            "ALTER TYPE earning_beneficiary ADD VALUE IF NOT EXISTS 'participating_business'"
        )
    op.add_column(
        "earnings",
        sa.Column(
            "participation_commission_amount",
            sa.Numeric(14, 2),
            server_default=sa.text("0"),
            nullable=False,
        ),
    )
    op.add_column("orders", sa.Column("participating_business_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        "orders_participating_business_id_fkey",
        "orders",
        "businesses",
        ["participating_business_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.add_column(
        "orders",
        sa.Column(
            "participation_commission_percent",
            sa.Numeric(5, 2),
            server_default=sa.text("0"),
            nullable=False,
        ),
    )
    op.add_column(
        "orders",
        sa.Column(
            "participation_commission_amount",
            sa.Numeric(14, 2),
            server_default=sa.text("0"),
            nullable=False,
        ),
    )
    op.add_column(
        "orders",
        sa.Column(
            "cash_collected_by_host",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
    )
    op.execute(
        "UPDATE orders SET participating_business_id = deals.participating_business_id "
        "FROM deals WHERE deals.id = orders.deal_id "
        "AND deals.participating_business_id IS NOT NULL "
        "AND orders.status NOT IN ('delivered', 'cancelled')"
    )


def downgrade() -> None:
    op.drop_column("orders", "cash_collected_by_host")
    op.drop_column("orders", "participation_commission_amount")
    op.drop_column("orders", "participation_commission_percent")
    op.drop_constraint("orders_participating_business_id_fkey", "orders", type_="foreignkey")
    op.drop_column("orders", "participating_business_id")
    op.drop_column("earnings", "participation_commission_amount")
