"""add delivery route runs

Revision ID: 06f6a2c83084
Revises: 0a8a8c53c0b9
Create Date: 2026-11-30 12:58:33.216686

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '06f6a2c83084'
down_revision: Union[str, Sequence[str], None] = '0a8a8c53c0b9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

RUNNING = sa.text('finished_at IS NULL')


def upgrade() -> None:
    op.create_table(
        'delivery_route_runs',
        sa.Column('route_id', sa.Uuid(), nullable=False),
        sa.Column('courier_id', sa.Uuid(), nullable=True),
        sa.Column('vehicle_id', sa.Uuid(), nullable=True),
        sa.Column('run_date', sa.Date(), nullable=False),
        sa.Column('started_at', sa.DateTime(), nullable=False),
        sa.Column('finished_at', sa.DateTime(), nullable=True),
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['courier_id'], ['users.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['route_id'], ['delivery_routes.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['vehicle_id'], ['delivery_vehicles.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        'uq_delivery_route_runs_one_running_per_courier',
        'delivery_route_runs',
        ['courier_id'],
        unique=True,
        postgresql_where=RUNNING,
    )
    op.create_index(
        'uq_delivery_route_runs_one_running_per_route',
        'delivery_route_runs',
        ['route_id'],
        unique=True,
        postgresql_where=RUNNING,
    )


def downgrade() -> None:
    op.drop_index('uq_delivery_route_runs_one_running_per_route', table_name='delivery_route_runs')
    op.drop_index(
        'uq_delivery_route_runs_one_running_per_courier', table_name='delivery_route_runs'
    )
    op.drop_table('delivery_route_runs')
