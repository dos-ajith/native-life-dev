"""create offers

Revision ID: f2b6d4a8c1e3
Revises: e9a3c7f1b5d2
Create Date: 2026-12-07 21:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "f2b6d4a8c1e3"
down_revision: str | Sequence[str] | None = "e9a3c7f1b5d2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

offer_kind = postgresql.ENUM("deal_publication", name="offer_kind", create_type=False)
offer_status = postgresql.ENUM(
    "pending",
    "accepted",
    "rejected",
    "expired",
    "withdrawn",
    name="offer_status",
    create_type=False,
)


def upgrade() -> None:
    offer_kind.create(op.get_bind(), checkfirst=False)
    offer_status.create(op.get_bind(), checkfirst=False)
    op.create_table(
        "offers",
        sa.Column("kind", offer_kind, nullable=False),
        sa.Column("subject_id", sa.Uuid(), nullable=False),
        sa.Column("search_id", sa.Uuid(), nullable=False),
        sa.Column("candidate_id", sa.Uuid(), nullable=False),
        sa.Column("status", offer_status, nullable=False),
        sa.Column("offered_at", sa.DateTime(), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.Column("decided_at", sa.DateTime(), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["candidate_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "uq_offers_one_pending_per_subject",
        "offers",
        ["kind", "subject_id"],
        unique=True,
        postgresql_where=sa.text("status = 'pending'"),
    )
    op.create_index("ix_offers_search_id", "offers", ["search_id"])
    op.create_index(
        "ix_offers_candidate_id_kind_offered_at",
        "offers",
        ["candidate_id", "kind", "offered_at"],
    )
    op.create_index(
        "ix_offers_expires_at",
        "offers",
        ["expires_at"],
        postgresql_where=sa.text("status = 'pending'"),
    )


def downgrade() -> None:
    op.drop_table("offers")
    offer_status.drop(op.get_bind(), checkfirst=False)
    offer_kind.drop(op.get_bind(), checkfirst=False)
