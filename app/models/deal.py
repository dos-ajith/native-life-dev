import enum
from datetime import datetime
from typing import TYPE_CHECKING, Any
from uuid import UUID

from geoalchemy2 import Geometry
from geoalchemy2.shape import to_shape
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Enum,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.business import Business
from app.models.category import Category

if TYPE_CHECKING:
    from app.models.deal_hold import DealHold
    from app.models.deal_image import DealImage
    from app.models.deal_invitation import DealInvitation
    from app.models.deal_item import DealItem
    from app.models.deal_native import DealNative
    from app.models.user import User

DEALS_ROOT_CATEGORY_NAME = "Deals"
BULK_DEAL_CATEGORY_SLUG = "bulk-deal"


class DealStatus(enum.StrEnum):
    DRAFT = "draft"
    PENDING_ACCEPTANCE = "pending_acceptance"
    HELD_FOR_REVIEW = "held_for_review"
    IN_REVIEW = "in_review"
    PUBLISHED = "published"
    BLOCKED = "blocked"
    PENDING_OWNER_APPROVAL = "pending_owner_approval"
    ON_HOLD = "on_hold"
    CLOSED = "closed"
    CANCELLED = "cancelled"
    EXPIRED = "expired"


class DealPurchaseMode(enum.StrEnum):
    INDIVIDUAL = "individual"
    ALL_TOGETHER = "all_together"


class DealType(enum.StrEnum):
    DEAL = "deal"
    BULK_DEAL = "bulk_deal"


class DealDeliveredBy(enum.StrEnum):
    BUSINESS = "business"
    DEAL_CREATOR = "deal_creator"
    DELIVERY_PARTNER = "delivery_partner"


class DealDeliveryOption(enum.StrEnum):
    INSTANT = "instant"
    ROUTE = "route"
    SELF_PICKUP = "self_pickup"
    GROUP = "group"


DELIVERY_OPTIONS_BY_DELIVERER = {
    DealDeliveredBy.BUSINESS: (
        DealDeliveryOption.INSTANT,
        DealDeliveryOption.ROUTE,
        DealDeliveryOption.SELF_PICKUP,
    ),
    DealDeliveredBy.DEAL_CREATOR: (DealDeliveryOption.INSTANT, DealDeliveryOption.GROUP),
    DealDeliveredBy.DELIVERY_PARTNER: (),
}

DEAL_TYPE_CATEGORY_NAMES = {
    DealType.DEAL: "Deal",
    DealType.BULK_DEAL: "Bulk Deal",
}


class Deal(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "deals"
    __table_args__ = (
        CheckConstraint("max_acceptances >= 1", name="ck_deals_max_acceptances_positive"),
        CheckConstraint(
            "accepted_count >= 0 AND accepted_count <= max_acceptances",
            name="ck_deals_accepted_count_within_max",
        ),
        Index("ix_deals_created_by", "created_by"),
        Index("ix_deals_business_id", "business_id"),
        Index("ix_deals_participating_business_id", "participating_business_id"),
        Index("ix_deals_category_id", "category_id"),
        Index(
            "ix_deals_published_at",
            "published_at",
            postgresql_where=text("status = 'published' AND deleted_at IS NULL"),
        ),
        Index(
            "ix_deals_acceptance_deadline",
            "acceptance_deadline",
            postgresql_where=text("status = 'pending_acceptance'"),
        ),
    )

    created_by: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    business_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("businesses.id", ondelete="CASCADE")
    )
    participating_business_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("businesses.id", ondelete="SET NULL"), default=None
    )
    stock_received_at: Mapped[datetime | None] = mapped_column(default=None)
    category_id: Mapped[UUID] = mapped_column(ForeignKey("categories.id", ondelete="RESTRICT"))
    name: Mapped[str] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text())
    status: Mapped[DealStatus] = mapped_column(
        Enum(
            DealStatus,
            name="deal_status",
            native_enum=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        default=DealStatus.DRAFT,
    )
    deal_type: Mapped[DealType] = mapped_column(
        Enum(
            DealType,
            name="deal_type",
            native_enum=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        server_default=DealType.DEAL.value,
        default=DealType.DEAL,
    )
    pre_booking_enabled: Mapped[bool] = mapped_column(
        Boolean(), server_default=text("false"), default=False
    )
    purchase_mode: Mapped[DealPurchaseMode] = mapped_column(
        Enum(
            DealPurchaseMode,
            name="deal_purchase_mode",
            native_enum=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        server_default=DealPurchaseMode.INDIVIDUAL.value,
        default=DealPurchaseMode.INDIVIDUAL,
    )
    max_acceptances: Mapped[int] = mapped_column(
        SmallInteger(), server_default=text("1"), default=1
    )
    accepted_count: Mapped[int] = mapped_column(SmallInteger(), server_default=text("0"), default=0)
    min_joiners: Mapped[int | None] = mapped_column(Integer(), default=None)
    joined_count: Mapped[int] = mapped_column(Integer(), server_default=text("0"), default=0)
    pickup_location: Mapped[str | None] = mapped_column(String(500), default=None)
    pickup_point: Mapped[Any | None] = mapped_column(
        Geometry(geometry_type="POINT", srid=4326, spatial_index=False), default=None
    )
    delivery_details: Mapped[str | None] = mapped_column(Text(), default=None)
    delivery_options: Mapped[list[str]] = mapped_column(
        ARRAY(String(20)),
        server_default=text("ARRAY['instant','route','self_pickup']::varchar[]"),
    )
    delivered_by: Mapped[DealDeliveredBy] = mapped_column(
        Enum(
            DealDeliveredBy,
            name="deal_delivered_by",
            native_enum=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        server_default=DealDeliveredBy.BUSINESS.value,
        default=DealDeliveredBy.BUSINESS,
    )
    route_requested: Mapped[bool] = mapped_column(
        Boolean(), server_default=text("false"), default=False
    )
    starts_at: Mapped[datetime | None] = mapped_column(default=None)
    valid_until: Mapped[datetime | None] = mapped_column(default=None)
    submitted_at: Mapped[datetime | None] = mapped_column(default=None)
    acceptance_deadline: Mapped[datetime | None] = mapped_column(default=None)
    published_at: Mapped[datetime | None] = mapped_column(default=None)
    deleted_at: Mapped[datetime | None] = mapped_column(default=None)

    creator: Mapped["User"] = relationship(foreign_keys=[created_by])
    business: Mapped[Business | None] = relationship(foreign_keys=[business_id])
    participating_business: Mapped[Business | None] = relationship(
        foreign_keys=[participating_business_id]
    )
    category: Mapped[Category] = relationship()
    natives: Mapped[list["DealNative"]] = relationship(
        cascade="all, delete-orphan", order_by="DealNative.created_at"
    )
    items: Mapped[list["DealItem"]] = relationship(
        cascade="all, delete-orphan", order_by="[DealItem.sort_order, DealItem.created_at]"
    )
    images: Mapped[list["DealImage"]] = relationship(
        primaryjoin="and_(DealImage.deal_id == Deal.id, DealImage.is_item_photo.is_(False))",
        cascade="all, delete-orphan",
        order_by="[DealImage.sort_order, DealImage.created_at]",
    )
    item_photos: Mapped[list["DealImage"]] = relationship(
        primaryjoin="and_(DealImage.deal_id == Deal.id, DealImage.is_item_photo.is_(True))",
        cascade="all, delete-orphan",
        overlaps="images",
    )
    accepted_invitation: Mapped["DealInvitation | None"] = relationship(
        primaryjoin="and_(DealInvitation.deal_id == Deal.id, DealInvitation.status == 'accepted')",
        viewonly=True,
        uselist=False,
    )
    active_hold: Mapped["DealHold | None"] = relationship(
        primaryjoin="and_(DealHold.deal_id == Deal.id, DealHold.released_at.is_(None))",
        viewonly=True,
        uselist=False,
        lazy="selectin",
    )

    @property
    def pickup_latitude(self) -> float | None:
        return to_shape(self.pickup_point).y if self.pickup_point is not None else None

    @property
    def pickup_longitude(self) -> float | None:
        return to_shape(self.pickup_point).x if self.pickup_point is not None else None

    @property
    def hub_location(self) -> str | None:
        if self.participating_business is None:
            return self.pickup_location
        return self.participating_business.address_line or self.participating_business.name

    @property
    def hub_latitude(self) -> float | None:
        if self.participating_business is None:
            return self.pickup_latitude
        return self.participating_business.latitude

    @property
    def hub_longitude(self) -> float | None:
        if self.participating_business is None:
            return self.pickup_longitude
        return self.participating_business.longitude
