"""add farm verifications

Revision ID: c5d8f2b7e3a9
Revises: b9e4c7a1f6d3
Create Date: 2026-12-17 16:00:00.000000

"""

from collections.abc import Sequence

import geoalchemy2
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "c5d8f2b7e3a9"
down_revision: str | Sequence[str] | None = "b9e4c7a1f6d3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

verification_status = postgresql.ENUM(name="seller_verification_status", create_type=False)
file_kind = postgresql.ENUM("photo", "document", name="farm_file_kind", create_type=False)


def upgrade() -> None:
    file_kind.create(op.get_bind(), checkfirst=True)
    op.create_table(
        "farm_verifications",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("status", verification_status, server_default="unsubmitted", nullable=False),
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
        sa.UniqueConstraint("user_id", name="uq_farm_verifications_user_id"),
    )
    op.create_table(
        "farm_verification_files",
        sa.Column("verification_id", sa.Uuid(), nullable=False),
        sa.Column("kind", file_kind, nullable=False),
        sa.Column("file_name", sa.String(255), nullable=False),
        sa.Column("content_type", sa.String(100), nullable=False),
        sa.Column("file_size_bytes", sa.Integer(), nullable=False),
        sa.Column("storage_path", sa.String(1024), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["verification_id"], ["farm_verifications.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_farm_verification_files_verification_id",
        "farm_verification_files",
        ["verification_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_farm_verification_files_verification_id", table_name="farm_verification_files"
    )
    op.drop_table("farm_verification_files")
    op.drop_table("farm_verifications")
    file_kind.drop(op.get_bind(), checkfirst=True)
