"""add booking cancellation policy and refunds

Revision ID: e5a1c7f3b9d2
Revises: 4d7e2b9c6a15
Create Date: 2026-12-02 18:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "e5a1c7f3b9d2"
down_revision: str | Sequence[str] | None = "4d7e2b9c6a15"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

DEFAULT_EXISTING_POLICY = '[{"min_days_before": 1, "charge_percent": "0"}]'
NOTIFICATION_TYPES = (
    "booking_refund_pending",
    "booking_refunded",
    "booking_refund_requested",
    "booking_refund_completed",
)
PERMISSIONS = {
    "booking.refund.view": "View booking refunds",
    "booking.refund.manage": "Mark booking refunds as refunded",
}

refund_reason = postgresql.ENUM(
    "customer_cancelled",
    "business_cancelled",
    "paid_after_cancel",
    name="booking_refund_reason",
    create_type=False,
)
refund_status = postgresql.ENUM(
    "pending", "refunded", "not_due", name="booking_refund_status", create_type=False
)


def upgrade() -> None:
    op.add_column(
        "bookings",
        sa.Column(
            "cancellation_policy",
            postgresql.JSONB(),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
    )
    op.execute(
        sa.text("UPDATE bookings SET cancellation_policy = CAST(:policy AS jsonb)").bindparams(
            policy=DEFAULT_EXISTING_POLICY
        )
    )
    bind = op.get_bind()
    refund_reason.create(bind, checkfirst=True)
    refund_status.create(bind, checkfirst=True)
    op.create_table(
        "booking_refunds",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "booking_id",
            sa.Uuid(),
            sa.ForeignKey("bookings.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column("reason", refund_reason, nullable=False),
        sa.Column("status", refund_status, nullable=False),
        sa.Column("days_before_start", sa.Integer(), nullable=True),
        sa.Column("paid_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("charge_percent", sa.Numeric(5, 2), nullable=False),
        sa.Column("charge_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("charge_tax_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("calculated_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("refund_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False),
        sa.Column("adjustment_reason", sa.String(500), nullable=True),
        sa.Column("provider_refund_id", sa.String(64), nullable=True),
        sa.Column(
            "refunded_by",
            sa.Uuid(),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("refunded_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
    )
    for name, description in PERMISSIONS.items():
        op.execute(
            sa.text(
                "INSERT INTO permissions (id, name, description) "
                "VALUES (gen_random_uuid(), :name, :description) "
                "ON CONFLICT (name) DO NOTHING"
            ).bindparams(name=name, description=description)
        )
    with op.get_context().autocommit_block():
        for value in NOTIFICATION_TYPES:
            op.execute(f"ALTER TYPE notification_type ADD VALUE IF NOT EXISTS '{value}'")


def downgrade() -> None:
    op.execute(
        sa.text("DELETE FROM permissions WHERE name IN :names").bindparams(
            sa.bindparam("names", value=tuple(PERMISSIONS), expanding=True)
        )
    )
    op.drop_table("booking_refunds")
    bind = op.get_bind()
    refund_status.drop(bind, checkfirst=True)
    refund_reason.drop(bind, checkfirst=True)
    op.drop_column("bookings", "cancellation_policy")
