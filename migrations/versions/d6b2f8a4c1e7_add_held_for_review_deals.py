"""add held for review deal status, notifications and permission

Revision ID: d6b2f8a4c1e7
Revises: c4e8a2f6d1b9
Create Date: 2026-12-18 10:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "d6b2f8a4c1e7"
down_revision: str | Sequence[str] | None = "c4e8a2f6d1b9"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

DEAL_STATUS = "held_for_review"
NOTIFICATION_TYPES = (
    "deal_held_for_review",
    "deal_review_published",
    "deal_review_rejected",
)
REVIEW_PERMISSION = "deal.review_held"
REVIEW_PERMISSION_DESCRIPTION = "Publish or reject deals held because of the seller's ratings"


def upgrade() -> None:
    with op.get_context().autocommit_block():
        op.execute(f"ALTER TYPE deal_status ADD VALUE IF NOT EXISTS '{DEAL_STATUS}'")
        for value in NOTIFICATION_TYPES:
            op.execute(f"ALTER TYPE notification_type ADD VALUE IF NOT EXISTS '{value}'")
    op.execute(
        sa.text(
            "INSERT INTO permissions (id, name, description) "
            "VALUES (gen_random_uuid(), :name, :description) "
            "ON CONFLICT (name) DO NOTHING"
        ).bindparams(name=REVIEW_PERMISSION, description=REVIEW_PERMISSION_DESCRIPTION)
    )


def downgrade() -> None:
    op.execute(
        sa.text("DELETE FROM permissions WHERE name = :name").bindparams(name=REVIEW_PERMISSION)
    )
