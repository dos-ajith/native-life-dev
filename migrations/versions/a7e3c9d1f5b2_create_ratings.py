"""create ratings

Revision ID: a7e3c9d1f5b2
Revises: d2f7a9c4e1b8
Create Date: 2026-12-04 20:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "a7e3c9d1f5b2"
down_revision: str | Sequence[str] | None = "d2f7a9c4e1b8"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

rating_subject = postgresql.ENUM(
    "deal", "promoter", "delivery_partner", "business", name="rating_subject", create_type=False
)


def upgrade() -> None:
    rating_subject.create(op.get_bind(), checkfirst=False)
    op.create_table(
        "ratings",
        sa.Column("order_id", sa.Uuid(), nullable=False),
        sa.Column("rater_id", sa.Uuid(), nullable=False),
        sa.Column("subject_type", rating_subject, nullable=False),
        sa.Column("deal_id", sa.Uuid(), nullable=True),
        sa.Column("business_id", sa.Uuid(), nullable=True),
        sa.Column("user_id", sa.Uuid(), nullable=True),
        sa.Column("score", sa.SmallInteger(), nullable=False),
        sa.Column("comment", sa.String(length=1000), nullable=True),
        sa.Column("comment_hidden_at", sa.DateTime(), nullable=True),
        sa.Column("comment_hidden_by", sa.Uuid(), nullable=True),
        sa.Column("comment_hidden_reason", sa.String(length=500), nullable=True),
        sa.Column("invalidated_at", sa.DateTime(), nullable=True),
        sa.Column("invalidated_by", sa.Uuid(), nullable=True),
        sa.Column("invalidation_reason", sa.String(length=500), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("score BETWEEN 1 AND 5", name="ck_ratings_score_in_range"),
        sa.CheckConstraint(
            "score > 2 OR comment IS NOT NULL", name="ck_ratings_low_score_has_comment"
        ),
        sa.CheckConstraint(
            "(subject_type = 'deal') = (deal_id IS NOT NULL) "
            "AND (subject_type = 'business') = (business_id IS NOT NULL) "
            "AND (subject_type IN ('promoter', 'delivery_partner')) = (user_id IS NOT NULL)",
            name="ck_ratings_target_matches_subject",
        ),
        sa.ForeignKeyConstraint(["order_id"], ["orders.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["rater_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["deal_id"], ["deals.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["comment_hidden_by"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["invalidated_by"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "uq_ratings_order_id_subject_type", "ratings", ["order_id", "subject_type"], unique=True
    )
    op.create_index(
        "ix_ratings_deal_id",
        "ratings",
        ["deal_id"],
        postgresql_where=sa.text("deal_id IS NOT NULL"),
    )
    op.create_index(
        "ix_ratings_business_id",
        "ratings",
        ["business_id"],
        postgresql_where=sa.text("business_id IS NOT NULL"),
    )
    op.create_index(
        "ix_ratings_user_id_subject_type",
        "ratings",
        ["user_id", "subject_type"],
        postgresql_where=sa.text("user_id IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_table("ratings")
    rating_subject.drop(op.get_bind(), checkfirst=False)
