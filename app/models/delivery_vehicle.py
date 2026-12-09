import enum
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import Enum, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.user import User

VEHICLE_NAME_LENGTH = 100
REGISTRATION_NUMBER_LENGTH = 20


class VehicleType(enum.StrEnum):
    BICYCLE = "bicycle"
    BIKE = "bike"
    AUTO = "auto"
    VAN = "van"
    TRUCK = "truck"


class VehicleVerificationStatus(enum.StrEnum):
    UNSUBMITTED = "unsubmitted"
    PENDING = "pending"
    VERIFIED = "verified"
    REJECTED = "rejected"


class VehicleDocumentType(enum.StrEnum):
    DRIVING_LICENCE = "driving_licence"
    REGISTRATION_CERTIFICATE = "registration_certificate"
    INSURANCE = "insurance"


MOTOR_VEHICLE_TYPES = frozenset(
    {VehicleType.BIKE, VehicleType.AUTO, VehicleType.VAN, VehicleType.TRUCK}
)


def _enum_column(enum_class: type[enum.StrEnum], name: str) -> Enum:
    return Enum(
        enum_class,
        name=name,
        native_enum=True,
        values_callable=lambda members: [member.value for member in members],
    )


class DeliveryVehicle(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "delivery_vehicles"
    __table_args__ = (Index("ix_delivery_vehicles_user_id", "user_id"),)

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    vehicle_type: Mapped[VehicleType] = mapped_column(_enum_column(VehicleType, "vehicle_type"))
    name: Mapped[str] = mapped_column(String(VEHICLE_NAME_LENGTH))
    is_active: Mapped[bool] = mapped_column(default=True)
    registration_number: Mapped[str | None] = mapped_column(
        String(REGISTRATION_NUMBER_LENGTH), default=None
    )
    verification_status: Mapped[VehicleVerificationStatus] = mapped_column(
        _enum_column(VehicleVerificationStatus, "vehicle_verification_status"),
        default=VehicleVerificationStatus.UNSUBMITTED,
        server_default=VehicleVerificationStatus.UNSUBMITTED.value,
    )
    rejection_reason: Mapped[str | None] = mapped_column(Text(), default=None)

    partner: Mapped["User"] = relationship(viewonly=True)
    documents: Mapped[list["DeliveryVehicleDocument"]] = relationship(
        cascade="all, delete-orphan", order_by="DeliveryVehicleDocument.document_type"
    )

    @property
    def is_motor_vehicle(self) -> bool:
        return self.vehicle_type in MOTOR_VEHICLE_TYPES

    @property
    def missing_documents(self) -> list[VehicleDocumentType]:
        if not self.is_motor_vehicle:
            return []
        uploaded = {document.document_type for document in self.documents}
        return [kind for kind in VehicleDocumentType if kind not in uploaded]

    def document_of(self, kind: VehicleDocumentType) -> "DeliveryVehicleDocument | None":
        return next((item for item in self.documents if item.document_type == kind), None)

    def require_new_review(self) -> None:
        if not self.is_motor_vehicle:
            self.verification_status = VehicleVerificationStatus.VERIFIED
            self.rejection_reason = None
            return
        if self.verification_status in (
            VehicleVerificationStatus.PENDING,
            VehicleVerificationStatus.VERIFIED,
        ):
            self.verification_status = VehicleVerificationStatus.UNSUBMITTED
        self.is_active = False


class DeliveryVehicleDocument(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "delivery_vehicle_documents"
    __table_args__ = (
        UniqueConstraint(
            "vehicle_id", "document_type", name="uq_delivery_vehicle_documents_vehicle_id_type"
        ),
    )

    vehicle_id: Mapped[UUID] = mapped_column(
        ForeignKey("delivery_vehicles.id", ondelete="CASCADE")
    )
    document_type: Mapped[VehicleDocumentType] = mapped_column(
        _enum_column(VehicleDocumentType, "vehicle_document_type")
    )
    file_name: Mapped[str] = mapped_column(String(255))
    content_type: Mapped[str] = mapped_column(String(100))
    file_size_bytes: Mapped[int] = mapped_column(Integer())
    storage_path: Mapped[str] = mapped_column(String(1024))
