from dataclasses import dataclass
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
from uuid import UUID

from sqlalchemy import and_, desc, exists, func, select
from sqlalchemy.orm import Session, defer, joinedload

from app.models.delivery_request import DeliveryRequest
from app.models.earning import DuesStatus, Earning, EarningBeneficiary
from app.models.escalation import Escalation
from app.models.gis_village import GisVillage
from app.models.offer import Offer, OfferKind, OfferStatus
from app.models.rating import Rating, RatingSubject
from app.models.user import User
from app.models.user_native_place import NativePlaceSlot, UserNativePlace
from app.repositories.delivery_partner_repository import is_delivery_partner
from app.repositories.delivery_request_repository import courier_holds_promoter_cash
from app.repositories.partner_availability_repository import has_online_partner
from app.repositories.rating_repository import RatingSummary, rating_summary

MONEY_STEP = Decimal("0.01")


@dataclass(frozen=True)
class VillagePartnerCount:
    village_id: UUID | None
    village_name: str | None
    count: int


@dataclass(frozen=True)
class PartnerCash:
    user_id: UUID
    name: str
    amount: Decimal


@dataclass(frozen=True)
class AcceptanceTime:
    accepted: int
    average_seconds: float


@dataclass(frozen=True)
class CancellationCounts:
    accepted: int
    cancelled: int


def _money(value: Decimal | None) -> Decimal:
    return Decimal(value or 0).quantize(MONEY_STEP, rounding=ROUND_HALF_UP)


class OperationsDashboardRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def online_partners_by_village(self, stale_before: datetime) -> list[VillagePartnerCount]:
        online = func.count()
        rows = self._db.execute(
            select(GisVillage.id, GisVillage.name, online)
            .select_from(User)
            .outerjoin(
                UserNativePlace,
                and_(
                    UserNativePlace.user_id == User.id,
                    UserNativePlace.slot == NativePlaceSlot.PRIMARY,
                ),
            )
            .outerjoin(GisVillage, GisVillage.id == UserNativePlace.village_id)
            .where(
                User.deleted_at.is_(None),
                is_delivery_partner(),
                has_online_partner(User.id, stale_before),
            )
            .group_by(GisVillage.id, GisVillage.name)
            .order_by(desc(online), GisVillage.name, GisVillage.id)
        )
        return [VillagePartnerCount(*row) for row in rows]

    def open_escalation_counts(self) -> dict[OfferKind, int]:
        rows = self._db.execute(
            select(Escalation.kind, func.count())
            .where(Escalation.resolution.is_(None))
            .group_by(Escalation.kind)
        )
        return {kind: count for kind, count in rows}

    def oldest_open_escalations(self, limit: int) -> list[Escalation]:
        return list(
            self._db.scalars(
                select(Escalation)
                .options(joinedload(Escalation.village).options(defer(GisVillage.geom)))
                .where(Escalation.resolution.is_(None))
                .order_by(Escalation.created_at, Escalation.id)
                .limit(limit)
            )
        )

    def platform_cash_total(self) -> Decimal:
        return _money(
            self._db.scalar(
                select(func.sum(Earning.dues_amount)).where(
                    Earning.beneficiary_type == EarningBeneficiary.COURIER,
                    Earning.dues_status == DuesStatus.OWED,
                )
            )
        )

    def promoter_cash_total(self) -> Decimal:
        return _money(
            self._db.scalar(
                select(func.sum(DeliveryRequest.cash_collected_amount)).where(
                    courier_holds_promoter_cash()
                )
            )
        )

    def partners_over_cash_limit(self, cash_limit: Decimal) -> list[PartnerCash]:
        owed = func.sum(Earning.dues_amount)
        rows = self._db.execute(
            select(User.id, func.concat(User.first_name, " ", User.last_name), owed)
            .join(Earning, Earning.user_id == User.id)
            .where(
                User.deleted_at.is_(None),
                is_delivery_partner(),
                Earning.beneficiary_type == EarningBeneficiary.COURIER,
                Earning.dues_status == DuesStatus.OWED,
            )
            .group_by(User.id)
            .having(owed > cash_limit)
            .order_by(desc(owed), User.id)
        )
        return [PartnerCash(user_id, name, _money(amount)) for user_id, name, amount in rows]

    def pending_offer_counts(self) -> dict[OfferKind, int]:
        rows = self._db.execute(
            select(Offer.kind, func.count())
            .where(Offer.status == OfferStatus.PENDING)
            .group_by(Offer.kind)
        )
        return {kind: count for kind, count in rows}

    def acceptance_times(self, since: datetime) -> dict[OfferKind, AcceptanceTime]:
        accepted = (
            select(Offer.kind, Offer.search_id, Offer.decided_at)
            .where(Offer.status == OfferStatus.ACCEPTED, Offer.decided_at >= since)
            .subquery()
        )
        searches = (
            select(Offer.search_id, func.min(Offer.offered_at).label("started_at"))
            .where(Offer.search_id.in_(select(accepted.c.search_id)))
            .group_by(Offer.search_id)
            .subquery()
        )
        seconds = func.extract("epoch", accepted.c.decided_at - searches.c.started_at)
        rows = self._db.execute(
            select(accepted.c.kind, func.count(), func.avg(seconds))
            .join(searches, searches.c.search_id == accepted.c.search_id)
            .group_by(accepted.c.kind)
        )
        return {
            kind: AcceptanceTime(accepted=count, average_seconds=float(average))
            for kind, count, average in rows
        }

    def instant_cancellations(self, since: datetime) -> CancellationCounts:
        cancelled_by_partner = exists().where(
            DeliveryRequest.id == Offer.subject_id,
            DeliveryRequest.courier_id == Offer.candidate_id,
            DeliveryRequest.courier_cancelled_at.is_not(None),
        )
        accepted, cancelled = self._db.execute(
            select(func.count(), func.count().filter(cancelled_by_partner)).where(
                Offer.kind == OfferKind.INSTANT_DELIVERY,
                Offer.status == OfferStatus.ACCEPTED,
                Offer.decided_at >= since,
            )
        ).one()
        return CancellationCounts(accepted=accepted, cancelled=cancelled)

    def rating_summaries(self) -> dict[RatingSubject, RatingSummary]:
        rows = self._db.execute(
            select(Rating.subject_type, func.count(Rating.id), func.avg(Rating.score))
            .where(Rating.invalidated_at.is_(None))
            .group_by(Rating.subject_type)
        )
        return {subject: rating_summary(count, average) for subject, count, average in rows}
