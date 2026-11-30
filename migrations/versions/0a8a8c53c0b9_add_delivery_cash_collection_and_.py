"""add delivery cash collection and attempts

Revision ID: 0a8a8c53c0b9
Revises: c4e8a2f61d93
Create Date: 2026-11-30 12:17:28.512761

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = '0a8a8c53c0b9'
down_revision: Union[str, Sequence[str], None] = 'c4e8a2f61d93'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

FAILURE_REASONS = (
    'customer_not_available',
    'customer_unreachable',
    'wrong_address',
    'customer_refused',
    'other',
)
NOTIFICATION_TYPES = (
    'delivery_attempt_failed',
    'delivery_failed',
    'delivery_failed_refund_due',
    'delivery_returned',
)


def upgrade() -> None:
    op.execute("ALTER TYPE delivery_request_status ADD VALUE IF NOT EXISTS 'failed'")
    for value in NOTIFICATION_TYPES:
        op.execute(f"ALTER TYPE notification_type ADD VALUE IF NOT EXISTS '{value}'")

    op.add_column(
        'delivery_requests',
        sa.Column('cash_collected_amount', sa.Numeric(precision=14, scale=2), nullable=True),
    )
    op.add_column('delivery_requests', sa.Column('cash_collected_at', sa.DateTime(), nullable=True))
    op.add_column(
        'delivery_requests',
        sa.Column('attempt_count', sa.SmallInteger(), server_default=sa.text('0'), nullable=False),
    )

    op.create_table(
        'delivery_attempts',
        sa.Column('delivery_request_id', sa.Uuid(), nullable=False),
        sa.Column('courier_id', sa.Uuid(), nullable=True),
        sa.Column('attempt_number', sa.SmallInteger(), nullable=False),
        sa.Column(
            'reason',
            postgresql.ENUM(*FAILURE_REASONS, name='delivery_failure_reason'),
            nullable=False,
        ),
        sa.Column('note', sa.String(length=500), nullable=True),
        sa.Column('proof_image_path', sa.String(length=512), nullable=True),
        sa.Column('attempted_at', sa.DateTime(), nullable=False),
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['courier_id'], ['users.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(
            ['delivery_request_id'], ['delivery_requests.id'], ondelete='CASCADE'
        ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        'ix_delivery_attempts_delivery_request_id',
        'delivery_attempts',
        ['delivery_request_id'],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index('ix_delivery_attempts_delivery_request_id', table_name='delivery_attempts')
    op.drop_table('delivery_attempts')
    postgresql.ENUM(name='delivery_failure_reason').drop(op.get_bind(), checkfirst=True)
    op.drop_column('delivery_requests', 'attempt_count')
    op.drop_column('delivery_requests', 'cash_collected_at')
    op.drop_column('delivery_requests', 'cash_collected_amount')
