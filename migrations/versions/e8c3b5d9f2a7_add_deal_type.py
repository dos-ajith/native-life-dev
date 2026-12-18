"""add deal type

Revision ID: e8c3b5d9f2a7
Revises: d2a7e9c4b6f1
Create Date: 2026-12-17 20:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "e8c3b5d9f2a7"
down_revision: str | Sequence[str] | None = "d2a7e9c4b6f1"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

DEAL_TYPE = postgresql.ENUM("deal", "bulk_deal", name="deal_type", create_type=False)

MARK_BULK_DEALS = """
WITH RECURSIVE deals_tree AS (
    SELECT id, slug, name, FALSE AS is_bulk
    FROM categories
    WHERE parent_id IS NULL AND lower(name) = 'deals'
    UNION
    SELECT child.id, child.slug, child.name,
        parent.is_bulk OR child.slug = 'bulk-deal' OR lower(child.name) = 'bulk deal'
    FROM categories child
    JOIN deals_tree parent ON child.parent_id = parent.id
)
UPDATE deals
SET deal_type = 'bulk_deal'
FROM deals_tree
WHERE deals.category_id = deals_tree.id AND deals_tree.is_bulk
"""


def upgrade() -> None:
    DEAL_TYPE.create(op.get_bind())
    op.add_column(
        "deals",
        sa.Column("deal_type", DEAL_TYPE, server_default="deal", nullable=False),
    )
    op.execute(MARK_BULK_DEALS)


def downgrade() -> None:
    op.drop_column("deals", "deal_type")
    DEAL_TYPE.drop(op.get_bind())
