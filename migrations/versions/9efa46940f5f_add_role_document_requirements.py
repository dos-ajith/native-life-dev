"""add role document requirements

Revision ID: 9efa46940f5f
Revises: e8b4c1d7f2a6
Create Date: 2026-12-10 22:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "9efa46940f5f"
down_revision: str | None = "e8b4c1d7f2a6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

FORMATS = ["pdf", "jpg", "png"]
DEFAULT_MAX_SIZE_MB = 5
DEFAULT_MAX_FILES = 1
STARTING_DOCUMENTS = (
    ("promoter", "id_proof", "ID proof", "Voter ID, passport, PAN card or driving licence", True),
    (
        "club-community",
        "club_registration",
        "Club registration certificate",
        "Registration certificate or a letter from the club",
        True,
    ),
    (
        "business-service-provider",
        "trade_licence",
        "Trade licence",
        "Issued by your local body",
        True,
    ),
    (
        "business-service-provider",
        "gst_certificate",
        "GST certificate",
        "Only if your business is GST registered",
        False,
    ),
    (
        "delivery-partner",
        "driving_licence",
        "Driving licence",
        "A valid licence for the vehicle you will use",
        True,
    ),
)


def upgrade() -> None:
    op.create_table(
        "role_document_requirements",
        sa.Column("role_id", sa.Uuid(), nullable=False),
        sa.Column("key", sa.String(length=64), nullable=False),
        sa.Column("label", sa.String(length=150), nullable=False),
        sa.Column("hint", sa.String(length=500), nullable=True),
        sa.Column("required", sa.Boolean(), nullable=False),
        sa.Column("formats", postgresql.ARRAY(sa.String(length=10)), nullable=False),
        sa.Column("max_size_mb", sa.Integer(), nullable=False),
        sa.Column("max_files", sa.Integer(), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["role_id"],
            ["roles.id"],
            name="role_document_requirements_role_id_fkey",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="role_document_requirements_pkey"),
        sa.UniqueConstraint("role_id", "key", name="uq_role_document_requirements_role_id_key"),
    )
    op.add_column(
        "role_upgrade_request_documents",
        sa.Column("document_key", sa.String(length=64), nullable=True),
    )
    connection = op.get_bind()
    next_order: dict[str, int] = {}
    for slug, key, label, hint, required in STARTING_DOCUMENTS:
        order = next_order.get(slug, 0)
        next_order[slug] = order + 1
        connection.execute(
            sa.text(
                "INSERT INTO role_document_requirements "
                "(id, role_id, key, label, hint, required, formats, max_size_mb, "
                "max_files, sort_order) "
                "SELECT gen_random_uuid(), id, :key, :label, :hint, :required, :formats, "
                ":max_size_mb, :max_files, :sort_order FROM roles WHERE slug = :slug"
            ),
            {
                "slug": slug,
                "key": key,
                "label": label,
                "hint": hint,
                "required": required,
                "formats": FORMATS,
                "max_size_mb": DEFAULT_MAX_SIZE_MB,
                "max_files": DEFAULT_MAX_FILES,
                "sort_order": order,
            },
        )


def downgrade() -> None:
    op.drop_column("role_upgrade_request_documents", "document_key")
    op.drop_table("role_document_requirements")
