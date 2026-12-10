"""remove delivery team

Revision ID: e8b4c1d7f2a6
Revises: c6d2f8a1e4b7
Create Date: 2026-12-10 18:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "e8b4c1d7f2a6"
down_revision: str | None = "c6d2f8a1e4b7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TEAM_PERMISSIONS = (
    "delivery_team.create",
    "delivery_team.view_own",
    "delivery_team.select_promoter",
)


def upgrade() -> None:
    permissions = sa.table("permissions", sa.column("name", sa.String()))
    op.execute(permissions.delete().where(permissions.c.name.in_(TEAM_PERMISSIONS)))
    op.drop_index("ix_delivery_routes_courier_id", table_name="delivery_routes")
    op.drop_constraint("delivery_routes_courier_id_fkey", "delivery_routes", type_="foreignkey")
    op.drop_column("delivery_routes", "courier_id")
    op.drop_constraint("delivery_routes_vehicle_id_fkey", "delivery_routes", type_="foreignkey")
    op.drop_column("delivery_routes", "vehicle_id")
    op.drop_constraint("users_promoter_id_fkey", "users", type_="foreignkey")
    op.drop_column("users", "promoter_id")
    op.drop_column("users", "courier_pay_per_delivery")


def downgrade() -> None:
    op.add_column(
        "users",
        sa.Column("courier_pay_per_delivery", sa.Numeric(precision=12, scale=2), nullable=True),
    )
    op.add_column("users", sa.Column("promoter_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        "users_promoter_id_fkey", "users", "users", ["promoter_id"], ["id"], ondelete="SET NULL"
    )
    op.add_column("delivery_routes", sa.Column("vehicle_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        "delivery_routes_vehicle_id_fkey",
        "delivery_routes",
        "delivery_vehicles",
        ["vehicle_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.add_column("delivery_routes", sa.Column("courier_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        "delivery_routes_courier_id_fkey",
        "delivery_routes",
        "users",
        ["courier_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_delivery_routes_courier_id", "delivery_routes", ["courier_id"])
