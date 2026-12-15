import enum
from datetime import datetime
from uuid import UUID

from sqlalchemy import Enum, ForeignKey, Index, text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class OfferKind(enum.StrEnum):
    DEAL_PUBLICATION = "deal_publication"
    INSTANT_DELIVERY = "instant_delivery"
    ROUTE_RUN = "route_run"
    DEAL_PARTICIPATION = "deal_participation"


class OfferStatus(enum.StrEnum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    EXPIRED = "expired"
    WITHDRAWN = "withdrawn"


offer_kind_type = Enum(
    OfferKind,
    name="offer_kind",
    native_enum=True,
    values_callable=lambda enum_cls: [member.value for member in enum_cls],
)


class Offer(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "offers"
    __table_args__ = (
        Index(
            "uq_offers_one_pending_per_subject",
            "kind",
            "subject_id",
            unique=True,
            postgresql_where=text("status = 'pending'"),
        ),
        Index("ix_offers_search_id", "search_id"),
        Index("ix_offers_candidate_id_kind_offered_at", "candidate_id", "kind", "offered_at"),
        Index("ix_offers_expires_at", "expires_at", postgresql_where=text("status = 'pending'")),
    )

    kind: Mapped[OfferKind] = mapped_column(offer_kind_type)
    subject_id: Mapped[UUID]
    search_id: Mapped[UUID]
    candidate_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    business_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("businesses.id", ondelete="CASCADE"), default=None
    )
    status: Mapped[OfferStatus] = mapped_column(
        Enum(
            OfferStatus,
            name="offer_status",
            native_enum=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        default=OfferStatus.PENDING,
    )
    offered_at: Mapped[datetime]
    expires_at: Mapped[datetime]
    decided_at: Mapped[datetime | None] = mapped_column(default=None)
