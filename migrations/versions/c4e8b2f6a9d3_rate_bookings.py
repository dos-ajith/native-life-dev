"""rate bookings

Revision ID: c4e8b2f6a9d3
Revises: a7e3c9d1f5b2
Create Date: 2026-12-07 12:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "c4e8b2f6a9d3"
down_revision: str | Sequence[str] | None = "a7e3c9d1f5b2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("ratings", sa.Column("booking_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        "ratings_booking_id_fkey",
        "ratings",
        "bookings",
        ["booking_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.alter_column("ratings", "order_id", existing_type=sa.Uuid(), nullable=True)
    op.create_check_constraint(
        "ck_ratings_order_or_booking", "ratings", "(order_id IS NULL) <> (booking_id IS NULL)"
    )
    op.create_check_constraint(
        "ck_ratings_booking_rates_business",
        "ratings",
        "booking_id IS NULL OR subject_type = 'business'",
    )
    op.create_index(
        "uq_ratings_booking_id",
        "ratings",
        ["booking_id"],
        unique=True,
        postgresql_where=sa.text("booking_id IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_index("uq_ratings_booking_id", table_name="ratings")
    op.drop_constraint("ck_ratings_booking_rates_business", "ratings", type_="check")
    op.drop_constraint("ck_ratings_order_or_booking", "ratings", type_="check")
    op.execute("DELETE FROM ratings WHERE order_id IS NULL")
    op.alter_column("ratings", "order_id", existing_type=sa.Uuid(), nullable=False)
    op.drop_constraint("ratings_booking_id_fkey", "ratings", type_="foreignkey")
    op.drop_column("ratings", "booking_id")
