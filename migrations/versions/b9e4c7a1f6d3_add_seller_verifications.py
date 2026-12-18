"""add seller verifications

Revision ID: b9e4c7a1f6d3
Revises: a7d3f1b9c5e2
Create Date: 2026-12-17 12:00:00.000000

"""

from collections.abc import Sequence

import geoalchemy2
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "b9e4c7a1f6d3"
down_revision: str | Sequence[str] | None = "a7d3f1b9c5e2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

verification_status = postgresql.ENUM(
    "unsubmitted",
    "pending",
    "needs_change",
    "approved",
    name="seller_verification_status",
    create_type=False,
)


def upgrade() -> None:
    verification_status.create(op.get_bind(), checkfirst=True)
    op.create_table(
        "seller_verifications",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("status", verification_status, server_default="unsubmitted", nullable=False),
        sa.Column("business_name", sa.String(150), nullable=True),
        sa.Column("address_line", sa.String(255), nullable=True),
        sa.Column(
            "location",
            geoalchemy2.types.Geometry(geometry_type="POINT", srid=4326, spatial_index=False),
            nullable=True,
        ),
        sa.Column("review_note", sa.Text(), nullable=True),
        sa.Column("submitted_at", sa.DateTime(), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", name="uq_seller_verifications_user_id"),
    )
    op.create_table(
        "seller_verification_documents",
        sa.Column("verification_id", sa.Uuid(), nullable=False),
        sa.Column("file_name", sa.String(255), nullable=False),
        sa.Column("content_type", sa.String(100), nullable=False),
        sa.Column("file_size_bytes", sa.Integer(), nullable=False),
        sa.Column("storage_path", sa.String(1024), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(
            ["verification_id"], ["seller_verifications.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_seller_verification_documents_verification_id",
        "seller_verification_documents",
        ["verification_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_seller_verification_documents_verification_id",
        table_name="seller_verification_documents",
    )
    op.drop_table("seller_verification_documents")
    op.drop_table("seller_verifications")
    verification_status.drop(op.get_bind(), checkfirst=True)
