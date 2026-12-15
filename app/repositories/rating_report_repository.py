from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import ColumnElement, Row, Select, func, or_, select
from sqlalchemy.orm import Session, aliased, defer, joinedload

from app.models.booking import Booking
from app.models.business import Business
from app.models.deal import Deal
from app.models.gis_village import GisVillage
from app.models.order import Order
from app.models.rating import Rating, RatingSubject
from app.models.rating_report import RatingReport
from app.models.user import User
from app.schemas.pagination import PaginationParams
from app.schemas.rating_report import RatingReportListQuery, RatingReportStatus

RatedUser = aliased(User)
Rater = aliased(User)
DealBusiness = aliased(Business)

TARGET_NAME = func.coalesce(
    Deal.name, Business.name, func.concat(RatedUser.first_name, " ", RatedUser.last_name)
)


@dataclass(frozen=True)
class ReceivedRating:
    rating: Rating
    target_name: str
    report: RatingReport | None


@dataclass(frozen=True)
class ReportedRating:
    report: RatingReport
    target_name: str
    rater_name: str
    order_number: str | None
    booking_number: str | None


def _to_received(row: Row[Rating, str, RatingReport]) -> ReceivedRating:
    rating, target_name, report = row
    return ReceivedRating(rating, target_name, report)


def _to_reported(row: Row[RatingReport, str, str, str, str]) -> ReportedRating:
    report, target_name, rater_name, order_number, booking_number = row
    return ReportedRating(report, target_name, rater_name, order_number, booking_number)


def _with_targets[*Ts](statement: Select[*Ts]) -> Select[*Ts]:
    return (
        statement.outerjoin(Deal, Deal.id == Rating.deal_id)
        .outerjoin(Business, Business.id == Rating.business_id)
        .outerjoin(RatedUser, RatedUser.id == Rating.user_id)
    )


def _received_by(user_id: UUID) -> ColumnElement[bool]:
    return or_(
        Rating.user_id == user_id,
        Business.owner_id == user_id,
        func.coalesce(DealBusiness.owner_id, Deal.created_by) == user_id,
    )


def _received(user_id: UUID) -> Select[Rating, str, RatingReport]:
    return (
        _with_targets(select(Rating, TARGET_NAME, RatingReport).select_from(Rating))
        .outerjoin(DealBusiness, DealBusiness.id == Deal.business_id)
        .outerjoin(RatingReport, RatingReport.rating_id == Rating.id)
        .where(_received_by(user_id))
        .execution_options(populate_existing=True)
    )


def _reported() -> Select[RatingReport, str, str, str, str]:
    return (
        _with_targets(
            select(
                RatingReport,
                TARGET_NAME,
                func.concat(Rater.first_name, " ", Rater.last_name),
                Order.order_number,
                Booking.booking_number,
            )
            .select_from(RatingReport)
            .join(Rating, Rating.id == RatingReport.rating_id)
        )
        .join(Rater, Rater.id == Rating.rater_id)
        .outerjoin(Order, Order.id == Rating.order_id)
        .outerjoin(Booking, Booking.id == Rating.booking_id)
        .options(
            joinedload(RatingReport.rating),
            joinedload(RatingReport.reporter),
            joinedload(RatingReport.resolved_by),
            joinedload(RatingReport.village).options(defer(GisVillage.geom)),
        )
        .execution_options(populate_existing=True)
    )


class RatingReportRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def add(self, report: RatingReport) -> RatingReport:
        self._db.add(report)
        self._db.flush()
        return report

    def get_for_update(self, report_id: UUID) -> RatingReport | None:
        return self._db.scalar(
            select(RatingReport)
            .where(RatingReport.id == report_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )

    def get_received(self, rating_id: UUID, user_id: UUID) -> ReceivedRating | None:
        row = self._db.execute(_received(user_id).where(Rating.id == rating_id)).first()
        return _to_received(row) if row is not None else None

    def list_received(
        self, user_id: UUID, subject: RatingSubject | None, params: PaginationParams
    ) -> tuple[list[ReceivedRating], int]:
        statement = _received(user_id)
        if subject is not None:
            statement = statement.where(Rating.subject_type == subject)
        total = self._count(statement.with_only_columns(Rating.id))
        rows = self._db.execute(
            statement.order_by(Rating.created_at.desc(), Rating.id)
            .offset((params.page - 1) * params.page_size)
            .limit(params.page_size)
        )
        return [_to_received(row) for row in rows], total

    def get_reported(self, report_id: UUID) -> ReportedRating | None:
        row = self._db.execute(_reported().where(RatingReport.id == report_id)).first()
        return _to_reported(row) if row is not None else None

    def list_reported(
        self, village_id: UUID | None, query: RatingReportListQuery, params: PaginationParams
    ) -> tuple[list[ReportedRating], int]:
        conditions: list[ColumnElement[bool]] = [
            RatingReport.outcome.is_(None)
            if query.status == RatingReportStatus.OPEN
            else RatingReport.outcome.is_not(None)
        ]
        if village_id is not None:
            conditions.append(RatingReport.village_id == village_id)
        if query.subject_type is not None:
            conditions.append(Rating.subject_type == query.subject_type)
        total = self._count(
            select(RatingReport.id)
            .join(Rating, Rating.id == RatingReport.rating_id)
            .where(*conditions)
        )
        rows = self._db.execute(
            _reported()
            .where(*conditions)
            .order_by(
                func.coalesce(RatingReport.resolved_at, RatingReport.created_at).desc(),
                RatingReport.id,
            )
            .offset((params.page - 1) * params.page_size)
            .limit(params.page_size)
        )
        return [_to_reported(row) for row in rows], total

    def _count(self, statement: Select[UUID]) -> int:
        return self._db.scalar(select(func.count()).select_from(statement.subquery())) or 0
