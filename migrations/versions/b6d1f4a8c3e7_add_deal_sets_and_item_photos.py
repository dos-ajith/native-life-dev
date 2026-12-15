"""add deal sets and item photos

Revision ID: b6d1f4a8c3e7
Revises: a3e9c5b1d8f2
Create Date: 2026-12-15 19:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "b6d1f4a8c3e7"
down_revision: str | None = "a3e9c5b1d8f2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

PURCHASE_MODE = postgresql.ENUM(
    "individual", "all_together", name="deal_purchase_mode", create_type=False
)


def upgrade() -> None:
    PURCHASE_MODE.create(op.get_bind())
    op.add_column(
        "deals",
        sa.Column("purchase_mode", PURCHASE_MODE, server_default="individual", nullable=False),
    )
    op.add_column(
        "deal_items",
        sa.Column("min_quantity", sa.Integer(), server_default=sa.text("1"), nullable=False),
    )
    op.create_check_constraint(
        "ck_deal_items_min_quantity_within_quantity",
        "deal_items",
        "min_quantity >= 1 AND (quantity IS NULL OR min_quantity <= quantity)",
    )
    op.add_column(
        "deal_images",
        sa.Column("is_item_photo", sa.Boolean(), server_default=sa.text("false"), nullable=False),
    )
    op.add_column("orders", sa.Column("deal_sets", sa.Integer(), nullable=True))
    op.create_check_constraint(
        "ck_orders_deal_sets_positive", "orders", "deal_sets IS NULL OR deal_sets > 0"
    )


def downgrade() -> None:
    op.drop_constraint("ck_orders_deal_sets_positive", "orders", type_="check")
    op.drop_column("orders", "deal_sets")
    op.drop_column("deal_images", "is_item_photo")
    op.drop_constraint("ck_deal_items_min_quantity_within_quantity", "deal_items", type_="check")
    op.drop_column("deal_items", "min_quantity")
    op.drop_column("deals", "purchase_mode")
    PURCHASE_MODE.drop(op.get_bind())
