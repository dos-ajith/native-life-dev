"""add seller verification review permission and notification types

Revision ID: d2a7e9c4b6f1
Revises: c5d8f2b7e3a9
Create Date: 2026-12-17 18:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "d2a7e9c4b6f1"
down_revision: str | Sequence[str] | None = "c5d8f2b7e3a9"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NOTIFICATION_TYPES = (
    "seller_verification_submitted",
    "seller_verification_approved",
    "seller_verification_needs_change",
    "farm_verification_submitted",
    "farm_verification_approved",
    "farm_verification_needs_change",
)
REVIEW_PERMISSION = "seller_verification.review"
REVIEW_PERMISSION_DESCRIPTION = "Review seller and farm fresh verification requests"


def upgrade() -> None:
    with op.get_context().autocommit_block():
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
