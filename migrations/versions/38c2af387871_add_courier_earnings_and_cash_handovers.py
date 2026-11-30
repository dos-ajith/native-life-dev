"""add courier earnings and cash handovers

Revision ID: 38c2af387871
Revises: b3d9e7a41c2f
Create Date: 2026-11-30 16:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '38c2af387871'
down_revision: Union[str, Sequence[str], None] = 'b3d9e7a41c2f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("ALTER TYPE earning_beneficiary ADD VALUE IF NOT EXISTS 'courier'")
    op.execute("ALTER TYPE payee_type ADD VALUE IF NOT EXISTS 'courier'")

    op.add_column(
        'users',
        sa.Column('courier_pay_per_delivery', sa.Numeric(precision=12, scale=2), nullable=True),
    )

    op.create_table(
        'delivery_cash_handovers',
        sa.Column('promoter_id', sa.Uuid(), nullable=True),
        sa.Column('courier_id', sa.Uuid(), nullable=True),
        sa.Column('amount', sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column('currency', sa.String(length=3), nullable=False),
        sa.Column('collection_count', sa.Integer(), nullable=False),
        sa.Column('received_at', sa.DateTime(), nullable=False),
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['promoter_id'], ['users.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['courier_id'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        'ix_delivery_cash_handovers_promoter_id', 'delivery_cash_handovers', ['promoter_id']
    )
    op.create_index(
        'ix_delivery_cash_handovers_courier_id', 'delivery_cash_handovers', ['courier_id']
    )

    op.add_column(
        'delivery_requests',
        sa.Column('courier_fee_amount', sa.Numeric(precision=14, scale=2), nullable=True),
    )
    op.add_column('delivery_requests', sa.Column('cash_handover_id', sa.Uuid(), nullable=True))
    op.create_foreign_key(
        'fk_delivery_requests_cash_handover_id',
        'delivery_requests',
        'delivery_cash_handovers',
        ['cash_handover_id'],
        ['id'],
        ondelete='SET NULL',
    )


def downgrade() -> None:
    op.drop_constraint(
        'fk_delivery_requests_cash_handover_id', 'delivery_requests', type_='foreignkey'
    )
    op.drop_column('delivery_requests', 'cash_handover_id')
    op.drop_column('delivery_requests', 'courier_fee_amount')
    op.drop_index('ix_delivery_cash_handovers_courier_id', table_name='delivery_cash_handovers')
    op.drop_index('ix_delivery_cash_handovers_promoter_id', table_name='delivery_cash_handovers')
    op.drop_table('delivery_cash_handovers')
    op.drop_column('users', 'courier_pay_per_delivery')
