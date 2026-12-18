from collections.abc import Collection
from dataclasses import dataclass
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import InstrumentedAttribute, Session

from app.models.rating import Rating, RatingSubject

AVERAGE_STEP = Decimal("0.01")


@dataclass(frozen=True)
class RatingSummary:
    count: int
    average: Decimal | None


def _target_column(subject: RatingSubject) -> InstrumentedAttribute[UUID | None]:
    if subject == RatingSubject.DEAL:
        return Rating.deal_id
    if subject == RatingSubject.BUSINESS:
        return Rating.business_id
    return Rating.user_id


def rating_summary(count: int, average: Decimal | None) -> RatingSummary:
    return RatingSummary(
        count=count,
        average=(
            Decimal(average).quantize(AVERAGE_STEP, rounding=ROUND_HALF_UP)
            if average is not None
            else None
        ),
    )


class RatingRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def add(self, rating: Rating) -> Rating:
        self._db.add(rating)
        self._db.flush()
        return rating

    def get(self, rating_id: UUID, for_update: bool = False) -> Rating | None:
        return self._db.get(Rating, rating_id, with_for_update=for_update)

    def exists_for_order(self, order_id: UUID, subject: RatingSubject) -> bool:
        stmt = select(Rating.id).where(Rating.order_id == order_id, Rating.subject_type == subject)
        return self._db.scalar(stmt) is not None

    def list_for_order(self, order_id: UUID) -> list[Rating]:
        return list(self._db.scalars(select(Rating).where(Rating.order_id == order_id)))

    def get_for_booking(self, booking_id: UUID) -> Rating | None:
        return self._db.scalar(select(Rating).where(Rating.booking_id == booking_id))

    def average_scores(
        self, subject: RatingSubject, target_ids: Collection[UUID]
    ) -> dict[UUID, float]:
        column = _target_column(subject)
        stmt = (
            select(column, func.avg(Rating.score))
            .where(
                Rating.subject_type == subject,
                column.in_(target_ids),
                Rating.invalidated_at.is_(None),
            )
            .group_by(column)
        )
        return {
            target_id: float(average)
            for target_id, average in self._db.execute(stmt)
            if target_id is not None
        }

    def summary(
        self, subject: RatingSubject, target_id: UUID, since: datetime | None = None
    ) -> RatingSummary:
        stmt = select(func.count(Rating.id), func.avg(Rating.score)).where(
            Rating.subject_type == subject,
            _target_column(subject) == target_id,
            Rating.invalidated_at.is_(None),
        )
        if since is not None:
            stmt = stmt.where(Rating.created_at >= since)
        count, average = self._db.execute(stmt).one()
        return rating_summary(count, average)
