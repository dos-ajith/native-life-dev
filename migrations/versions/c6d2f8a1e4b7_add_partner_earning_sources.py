"""add partner earning sources

Revision ID: c6d2f8a1e4b7
Revises: a4c8e1f6b2d9
Create Date: 2026-12-10 16:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "c6d2f8a1e4b7"
down_revision: str | None = "a4c8e1f6b2d9"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

OLD_SOURCE_CHECK = "num_nonnulls(order_id, booking_id) = 1"
NEW_SOURCE_CHECK = (
    "num_nonnulls(order_id, booking_id, delivery_request_id, route_run_id) = 1"
    " OR (source_type::text = 'route_run'"
    " AND num_nonnulls(order_id, booking_id, delivery_request_id) = 0)"
)


def upgrade() -> None:
    with op.get_context().autocommit_block():
        op.execute("ALTER TYPE earning_source ADD VALUE IF NOT EXISTS 'delivery_request'")
        op.execute("ALTER TYPE earning_source ADD VALUE IF NOT EXISTS 'route_run'")
    op.add_column("earnings", sa.Column("delivery_request_id", sa.Uuid(), nullable=True))
    op.add_column("earnings", sa.Column("route_run_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        "fk_earnings_delivery_request_id",
        "earnings",
        "delivery_requests",
        ["delivery_request_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_foreign_key(
        "fk_earnings_route_run_id",
        "earnings",
        "delivery_route_runs",
        ["route_run_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_unique_constraint(
        "uq_earnings_delivery_request_beneficiary",
        "earnings",
        ["delivery_request_id", "beneficiary_type"],
    )
    op.create_unique_constraint(
        "uq_earnings_route_run_beneficiary", "earnings", ["route_run_id", "beneficiary_type"]
    )
    op.drop_constraint("ck_earnings_exactly_one_source", "earnings", type_="check")
    op.create_check_constraint("ck_earnings_exactly_one_source", "earnings", NEW_SOURCE_CHECK)


def downgrade() -> None:
    op.execute("DELETE FROM earnings WHERE delivery_request_id IS NOT NULL")
    op.execute("DELETE FROM earnings WHERE source_type::text = 'route_run'")
    op.drop_constraint("ck_earnings_exactly_one_source", "earnings", type_="check")
    op.create_check_constraint("ck_earnings_exactly_one_source", "earnings", OLD_SOURCE_CHECK)
    op.drop_constraint("uq_earnings_route_run_beneficiary", "earnings", type_="unique")
    op.drop_constraint("uq_earnings_delivery_request_beneficiary", "earnings", type_="unique")
    op.drop_constraint("fk_earnings_route_run_id", "earnings", type_="foreignkey")
    op.drop_constraint("fk_earnings_delivery_request_id", "earnings", type_="foreignkey")
    op.drop_column("earnings", "route_run_id")
    op.drop_column("earnings", "delivery_request_id")
