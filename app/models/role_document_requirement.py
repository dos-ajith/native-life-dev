import enum
from uuid import UUID

from sqlalchemy import Boolean, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

DOCUMENT_KEY_LENGTH = 64
DOCUMENT_LABEL_LENGTH = 150
DOCUMENT_HINT_LENGTH = 500
DOCUMENT_FORMAT_LENGTH = 10


class DocumentFormat(enum.StrEnum):
    PDF = "pdf"
    JPG = "jpg"
    PNG = "png"


class RoleDocumentRequirement(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "role_document_requirements"
    __table_args__ = (
        UniqueConstraint("role_id", "key", name="uq_role_document_requirements_role_id_key"),
    )

    role_id: Mapped[UUID] = mapped_column(ForeignKey("roles.id", ondelete="CASCADE"))
    key: Mapped[str] = mapped_column(String(DOCUMENT_KEY_LENGTH))
    label: Mapped[str] = mapped_column(String(DOCUMENT_LABEL_LENGTH))
    hint: Mapped[str | None] = mapped_column(String(DOCUMENT_HINT_LENGTH), default=None)
    required: Mapped[bool] = mapped_column(Boolean())
    formats: Mapped[list[str]] = mapped_column(ARRAY(String(DOCUMENT_FORMAT_LENGTH)))
    max_size_mb: Mapped[int] = mapped_column(Integer())
    max_files: Mapped[int] = mapped_column(Integer())
    sort_order: Mapped[int] = mapped_column(Integer(), default=0)
