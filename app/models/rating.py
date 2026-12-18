import enum
from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, Enum, ForeignKey, Index, SmallInteger, String, text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

MIN_SCORE = 1
MAX_SCORE = 5
LOW_SCORE_MAXIMUM = 2
COMMENT_LENGTH = 1000
MODERATION_REASON_LENGTH = 500


class RatingSubject(enum.StrEnum):
    DEAL = "deal"
    PROMOTER = "promoter"
    DELIVERY_PARTNER = "delivery_partner"
    BUSINESS = "business"
    SELLER = "seller"


def is_low_score(score: int) -> bool:
    return score <= LOW_SCORE_MAXIMUM


class Rating(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "ratings"
    __table_args__ = (
        CheckConstraint(
            f"score BETWEEN {MIN_SCORE} AND {MAX_SCORE}", name="ck_ratings_score_in_range"
        ),
        CheckConstraint(
            f"score > {LOW_SCORE_MAXIMUM} OR comment IS NOT NULL",
            name="ck_ratings_low_score_has_comment",
        ),
        CheckConstraint(
            "(subject_type = 'deal') = (deal_id IS NOT NULL) "
            "AND (subject_type = 'business') = (business_id IS NOT NULL) "
            "AND (subject_type IN ('promoter', 'delivery_partner', 'seller')) "
            "= (user_id IS NOT NULL)",
            name="ck_ratings_target_matches_subject",
        ),
        CheckConstraint(
            "(order_id IS NULL) <> (booking_id IS NULL)",
            name="ck_ratings_order_or_booking",
        ),
        CheckConstraint(
            "booking_id IS NULL OR subject_type = 'business'",
            name="ck_ratings_booking_rates_business",
        ),
        Index("uq_ratings_order_id_subject_type", "order_id", "subject_type", unique=True),
        Index(
            "uq_ratings_booking_id",
            "booking_id",
            unique=True,
            postgresql_where=text("booking_id IS NOT NULL"),
        ),
        Index(
            "ix_ratings_deal_id",
            "deal_id",
            postgresql_where=text("deal_id IS NOT NULL"),
        ),
        Index(
            "ix_ratings_business_id",
            "business_id",
            postgresql_where=text("business_id IS NOT NULL"),
        ),
        Index(
            "ix_ratings_user_id_subject_type",
            "user_id",
            "subject_type",
            postgresql_where=text("user_id IS NOT NULL"),
        ),
    )

    order_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("orders.id", ondelete="CASCADE"), default=None
    )
    booking_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("bookings.id", ondelete="CASCADE"), default=None
    )
    rater_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    subject_type: Mapped[RatingSubject] = mapped_column(
        Enum(
            RatingSubject,
            name="rating_subject",
            native_enum=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        )
    )
    deal_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("deals.id", ondelete="CASCADE"), default=None
    )
    business_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("businesses.id", ondelete="CASCADE"), default=None
    )
    user_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), default=None
    )
    score: Mapped[int] = mapped_column(SmallInteger())
    comment: Mapped[str | None] = mapped_column(String(COMMENT_LENGTH), default=None)
    comment_hidden_at: Mapped[datetime | None] = mapped_column(default=None)
    comment_hidden_by: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), default=None
    )
    comment_hidden_reason: Mapped[str | None] = mapped_column(
        String(MODERATION_REASON_LENGTH), default=None
    )
    invalidated_at: Mapped[datetime | None] = mapped_column(default=None)
    invalidated_by: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), default=None
    )
    invalidation_reason: Mapped[str | None] = mapped_column(
        String(MODERATION_REASON_LENGTH), default=None
    )
