"""add delivery request courier and delivery alerts

Revision ID: b3d9e7a41c2f
Revises: 06f6a2c83084
Create Date: 2026-11-30 15:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'b3d9e7a41c2f'
down_revision: Union[str, Sequence[str], None] = '06f6a2c83084'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

NOTIFICATION_TYPES = (
    'delivery_stop_added',
    'delivery_instant_stop_added',
    'delivery_stop_cancelled',
    'delivery_route_assigned',
    'delivery_route_unassigned',
    'delivery_stop_rescheduled',
)

BACKFILL_DELIVERED = """
UPDATE delivery_requests SET courier_id = delivered_by_id
WHERE status::text = 'delivered' AND delivered_by_id IS NOT NULL
"""
BACKFILL_FAILED = """
UPDATE delivery_requests AS request SET courier_id = attempt.courier_id
FROM (
    SELECT DISTINCT ON (delivery_request_id) delivery_request_id, courier_id
    FROM delivery_attempts
    ORDER BY delivery_request_id, attempt_number DESC
) AS attempt
WHERE request.id = attempt.delivery_request_id AND request.status::text = 'failed'
"""
BACKFILL_FROM_ROUTE = """
UPDATE delivery_requests AS request SET courier_id = route.courier_id
FROM delivery_routes AS route
WHERE request.route_id = route.id
  AND request.courier_id IS NULL
  AND (
      request.status::text = 'accepted'
      OR (request.status::text = 'cancelled' AND request.promoter_id IS NOT NULL)
  )
"""


def upgrade() -> None:
    for value in NOTIFICATION_TYPES:
        op.execute(f"ALTER TYPE notification_type ADD VALUE IF NOT EXISTS '{value}'")
    op.add_column(
        'user_notification_settings',
        sa.Column('delivery_alerts', sa.Boolean(), server_default=sa.true(), nullable=False),
    )
    op.add_column('delivery_requests', sa.Column('courier_id', sa.Uuid(), nullable=True))
    op.create_foreign_key(
        'fk_delivery_requests_courier_id_users',
        'delivery_requests',
        'users',
        ['courier_id'],
        ['id'],
        ondelete='SET NULL',
    )
    op.create_index(
        'ix_delivery_requests_courier_id_delivery_date',
        'delivery_requests',
        ['courier_id', 'delivery_date'],
    )
    op.execute(BACKFILL_DELIVERED)
    op.execute(BACKFILL_FAILED)
    op.execute(BACKFILL_FROM_ROUTE)


def downgrade() -> None:
    op.drop_index('ix_delivery_requests_courier_id_delivery_date', table_name='delivery_requests')
    op.drop_constraint(
        'fk_delivery_requests_courier_id_users', 'delivery_requests', type_='foreignkey'
    )
    op.drop_column('delivery_requests', 'courier_id')
    op.drop_column('user_notification_settings', 'delivery_alerts')
