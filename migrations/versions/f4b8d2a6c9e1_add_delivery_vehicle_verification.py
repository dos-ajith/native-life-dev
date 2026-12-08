"""add delivery vehicle verification and documents

Revision ID: f4b8d2a6c9e1
Revises: e1c5b7a9d3f6
Create Date: 2026-12-08 22:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "f4b8d2a6c9e1"
down_revision: str | Sequence[str] | None = "e1c5b7a9d3f6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

verification_status = postgresql.ENUM(
    "unsubmitted",
    "pending",
    "verified",
    "rejected",
    name="vehicle_verification_status",
    create_type=False,
)
document_type = postgresql.ENUM(
    "driving_licence",
    "registration_certificate",
    "insurance",
    name="vehicle_document_type",
    create_type=False,
)


def upgrade() -> None:
    verification_status.create(op.get_bind(), checkfirst=True)
    document_type.create(op.get_bind(), checkfirst=True)
    op.add_column(
        "delivery_vehicles", sa.Column("registration_number", sa.String(20), nullable=True)
    )
    op.add_column(
        "delivery_vehicles",
        sa.Column(
            "verification_status",
            verification_status,
            server_default="unsubmitted",
            nullable=False,
        ),
    )
    op.add_column("delivery_vehicles", sa.Column("rejection_reason", sa.Text(), nullable=True))
    op.create_table(
        "delivery_vehicle_documents",
        sa.Column("vehicle_id", sa.Uuid(), nullable=False),
        sa.Column("document_type", document_type, nullable=False),
        sa.Column("file_name", sa.String(255), nullable=False),
        sa.Column("content_type", sa.String(100), nullable=False),
        sa.Column("file_size_bytes", sa.Integer(), nullable=False),
        sa.Column("storage_path", sa.String(1024), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["vehicle_id"], ["delivery_vehicles.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "vehicle_id", "document_type", name="uq_delivery_vehicle_documents_vehicle_id_type"
        ),
    )


def downgrade() -> None:
    op.drop_table("delivery_vehicle_documents")
    op.drop_column("delivery_vehicles", "rejection_reason")
    op.drop_column("delivery_vehicles", "verification_status")
    op.drop_column("delivery_vehicles", "registration_number")
    document_type.drop(op.get_bind(), checkfirst=True)
    verification_status.drop(op.get_bind(), checkfirst=True)
