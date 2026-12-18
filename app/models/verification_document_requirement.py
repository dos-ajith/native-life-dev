import enum

from sqlalchemy import Boolean, Enum, Integer, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.role_document_requirement import (
    DOCUMENT_FORMAT_LENGTH,
    DOCUMENT_HINT_LENGTH,
    DOCUMENT_KEY_LENGTH,
    DOCUMENT_LABEL_LENGTH,
)


class VerificationPurpose(enum.StrEnum):
    SELLER = "seller"
    FARM = "farm"


class VerificationDocumentRequirement(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "verification_document_requirements"
    __table_args__ = (
        UniqueConstraint(
            "purpose", "key", name="uq_verification_document_requirements_purpose_key"
        ),
    )

    purpose: Mapped[VerificationPurpose] = mapped_column(
        Enum(
            VerificationPurpose,
            name="verification_purpose",
            native_enum=True,
            values_callable=lambda members: [member.value for member in members],
        )
    )
    key: Mapped[str] = mapped_column(String(DOCUMENT_KEY_LENGTH))
    label: Mapped[str] = mapped_column(String(DOCUMENT_LABEL_LENGTH))
    hint: Mapped[str | None] = mapped_column(String(DOCUMENT_HINT_LENGTH), default=None)
    required: Mapped[bool] = mapped_column(Boolean())
    formats: Mapped[list[str]] = mapped_column(ARRAY(String(DOCUMENT_FORMAT_LENGTH)))
    max_size_mb: Mapped[int] = mapped_column(Integer())
    max_files: Mapped[int] = mapped_column(Integer())
    sort_order: Mapped[int] = mapped_column(Integer(), default=0)
