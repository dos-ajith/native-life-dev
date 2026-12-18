"""add seller as a rating subject

Revision ID: c4e8a2f6d1b9
Revises: b3f7c1e9d5a2
Create Date: 2026-12-17 23:30:00.000000

"""

from collections.abc import Sequence

from alembic import op

revision: str = "c4e8a2f6d1b9"
down_revision: str | Sequence[str] | None = "b3f7c1e9d5a2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TARGET_CHECK = "ck_ratings_target_matches_subject"
OLD_TARGET_CHECK = (
    "(subject_type = 'deal') = (deal_id IS NOT NULL) "
    "AND (subject_type = 'business') = (business_id IS NOT NULL) "
    "AND (subject_type IN ('promoter', 'delivery_partner')) = (user_id IS NOT NULL)"
)
NEW_TARGET_CHECK = (
    "(subject_type = 'deal') = (deal_id IS NOT NULL) "
    "AND (subject_type = 'business') = (business_id IS NOT NULL) "
    "AND (subject_type IN ('promoter', 'delivery_partner', 'seller')) = (user_id IS NOT NULL)"
)


def upgrade() -> None:
    with op.get_context().autocommit_block():
        op.execute("ALTER TYPE rating_subject ADD VALUE IF NOT EXISTS 'seller'")
    op.drop_constraint(TARGET_CHECK, "ratings", type_="check")
    op.create_check_constraint(TARGET_CHECK, "ratings", NEW_TARGET_CHECK)


def downgrade() -> None:
    op.execute("DELETE FROM ratings WHERE subject_type::text = 'seller'")
    op.drop_constraint(TARGET_CHECK, "ratings", type_="check")
    op.create_check_constraint(TARGET_CHECK, "ratings", OLD_TARGET_CHECK)
