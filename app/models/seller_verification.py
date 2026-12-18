import enum
from datetime import datetime
from typing import TYPE_CHECKING, Any
from uuid import UUID

from geoalchemy2 import Geometry
from geoalchemy2.shape import to_shape
from sqlalchemy import Enum, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.role_document_requirement import DOCUMENT_KEY_LENGTH

if TYPE_CHECKING:
    from app.models.user import User

BUSINESS_NAME_LENGTH = 150
ADDRESS_LINE_LENGTH = 255


class SellerVerificationStatus(enum.StrEnum):
    UNSUBMITTED = "unsubmitted"
    PENDING = "pending"
    NEEDS_CHANGE = "needs_change"
    APPROVED = "approved"


VERIFICATION_STATUS_TYPE = Enum(
    SellerVerificationStatus,
    name="seller_verification_status",
    native_enum=True,
    values_callable=lambda members: [member.value for member in members],
)


class SellerVerification(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "seller_verifications"
    __table_args__ = (UniqueConstraint("user_id", name="uq_seller_verifications_user_id"),)

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    status: Mapped[SellerVerificationStatus] = mapped_column(
        VERIFICATION_STATUS_TYPE,
        default=SellerVerificationStatus.UNSUBMITTED,
        server_default=SellerVerificationStatus.UNSUBMITTED.value,
    )
    business_name: Mapped[str | None] = mapped_column(String(BUSINESS_NAME_LENGTH), default=None)
    address_line: Mapped[str | None] = mapped_column(String(ADDRESS_LINE_LENGTH), default=None)
    location: Mapped[Any | None] = mapped_column(
        Geometry(geometry_type="POINT", srid=4326, spatial_index=False), default=None
    )
    review_note: Mapped[str | None] = mapped_column(Text(), default=None)
    submitted_at: Mapped[datetime | None] = mapped_column(default=None)

    seller: Mapped["User"] = relationship(viewonly=True)
    files: Mapped[list["SellerVerificationDocument"]] = relationship(
        cascade="all, delete-orphan", order_by="SellerVerificationDocument.created_at"
    )

    @property
    def latitude(self) -> float | None:
        return float(to_shape(self.location).y) if self.location is not None else None

    @property
    def longitude(self) -> float | None:
        return float(to_shape(self.location).x) if self.location is not None else None

    @property
    def has_details(self) -> bool:
        details = (self.business_name, self.address_line, self.location)
        return all(detail is not None for detail in details)


class SellerVerificationDocument(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "seller_verification_documents"
    __table_args__ = (Index("ix_seller_verification_documents_verification_id", "verification_id"),)

    verification_id: Mapped[UUID] = mapped_column(
        ForeignKey("seller_verifications.id", ondelete="CASCADE")
    )
    document_key: Mapped[str | None] = mapped_column(String(DOCUMENT_KEY_LENGTH), default=None)
    file_name: Mapped[str] = mapped_column(String(255))
    content_type: Mapped[str] = mapped_column(String(100))
    file_size_bytes: Mapped[int] = mapped_column(Integer())
    storage_path: Mapped[str] = mapped_column(String(1024))
