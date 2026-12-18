"""add verification document requirements

Revision ID: f4b8d1c6a3e9
Revises: e8c3b5d9f2a7
Create Date: 2026-12-17 21:30:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "f4b8d1c6a3e9"
down_revision: str | Sequence[str] | None = "e8c3b5d9f2a7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

PURPOSE = postgresql.ENUM("seller", "farm", name="verification_purpose", create_type=False)
FORMATS = ["pdf", "jpg", "png"]
MAX_SIZE_MB = 10
MAX_FILES = 5
STARTING_DOCUMENTS = (
    (
        "seller",
        "seller_proof",
        "Seller proof",
        "Any document that shows your name or business, such as a licence, bill or ID",
    ),
    (
        "farm",
        "farm_proof",
        "Farm proof",
        "Any document that shows the farm is yours, such as a land record or lease",
    ),
)


def upgrade() -> None:
    PURPOSE.create(op.get_bind())
    op.create_table(
        "verification_document_requirements",
        sa.Column("purpose", PURPOSE, nullable=False),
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
        sa.PrimaryKeyConstraint("id", name="verification_document_requirements_pkey"),
        sa.UniqueConstraint(
            "purpose", "key", name="uq_verification_document_requirements_purpose_key"
        ),
    )
    op.add_column(
        "seller_verification_documents",
        sa.Column("document_key", sa.String(length=64), nullable=True),
    )
    op.add_column(
        "farm_verification_files",
        sa.Column("document_key", sa.String(length=64), nullable=True),
    )
    connection = op.get_bind()
    for purpose, key, label, hint in STARTING_DOCUMENTS:
        connection.execute(
            sa.text(
                "INSERT INTO verification_document_requirements "
                "(id, purpose, key, label, hint, required, formats, max_size_mb, "
                "max_files, sort_order) "
                "VALUES (gen_random_uuid(), CAST(:purpose AS verification_purpose), :key, :label, "
                ":hint, TRUE, :formats, :max_size_mb, :max_files, 0)"
            ),
            {
                "purpose": purpose,
                "key": key,
                "label": label,
                "hint": hint,
                "formats": FORMATS,
                "max_size_mb": MAX_SIZE_MB,
                "max_files": MAX_FILES,
            },
        )
    op.execute("UPDATE seller_verification_documents SET document_key = 'seller_proof'")
    op.execute(
        "UPDATE farm_verification_files SET document_key = 'farm_proof' WHERE kind = 'document'"
    )


def downgrade() -> None:
    op.drop_column("farm_verification_files", "document_key")
    op.drop_column("seller_verification_documents", "document_key")
    op.drop_table("verification_document_requirements")
    PURPOSE.drop(op.get_bind())
