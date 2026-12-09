from collections.abc import Collection
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import ColumnElement, Select, and_, exists, func, or_, select
from sqlalchemy.orm import Session

from app.models.delivery_attempt import DeliveryAttempt
from app.models.delivery_request import (
    ACTIVE_REQUEST_STATUSES,
    DeliveryRequest,
    DeliveryRequestStatus,
)
from app.models.delivery_route import DeliveryRoute, coverage_path
from app.models.delivery_settings import DeliverySettings
from app.models.order import DeliveryOption, Order
from app.repositories.spatial import METERS_PER_KM, as_geography, point_from_coordinates

OPEN_ROUTE_STATUSES = ACTIVE_REQUEST_STATUSES | {DeliveryRequestStatus.AWAITING_PAYMENT}


def _partner_matched() -> ColumnElement[bool]:
    return and_(
        DeliveryRequest.option == DeliveryOption.INSTANT,
        DeliveryRequest.promoter_id.is_(None),
        DeliveryRequest.route_id.is_(None),
        DeliveryRequest.escalated_at.is_(None),
    )


def route_covers_order(order_location: Any) -> ColumnElement[bool]:
    return or_(
        DeliveryRoute.village_id == Order.shipping_village_id,
        func.ST_DWithin(
            as_geography(coverage_path()),
            as_geography(order_location),
            DeliveryRoute.coverage_radius_m,
        ),
    )


class DeliveryRequestRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def add(self, request: DeliveryRequest) -> DeliveryRequest:
        self._db.add(request)
        self._db.flush()
        return request

    def get(self, request_id: UUID, for_update: bool = False) -> DeliveryRequest | None:
        query = select(DeliveryRequest).where(DeliveryRequest.id == request_id)
        if for_update:
            query = query.with_for_update()
        return self._db.scalar(query.execution_options(populate_existing=True))

    def delivered_for_order(self, order_id: UUID) -> DeliveryRequest | None:
        return self._db.scalars(
            select(DeliveryRequest).where(
                DeliveryRequest.order_id == order_id,
                DeliveryRequest.status == DeliveryRequestStatus.DELIVERED,
            )
        ).first()

    def delivered_with_orders(
        self, order_ids: Collection[UUID]
    ) -> list[tuple[DeliveryRequest, Order]]:
        if not order_ids:
            return []
        rows = self._db.execute(
            select(DeliveryRequest, Order)
            .join(Order, Order.id == DeliveryRequest.order_id)
            .where(
                DeliveryRequest.order_id.in_(order_ids),
                DeliveryRequest.status == DeliveryRequestStatus.DELIVERED,
            )
        ).all()
        return [(row[0], row[1]) for row in rows]

    def list_awaiting_pickup(self, order_ids: Collection[UUID]) -> list[DeliveryRequest]:
        return list(
            self._db.scalars(
                select(DeliveryRequest).where(
                    DeliveryRequest.order_id.in_(order_ids),
                    DeliveryRequest.status == DeliveryRequestStatus.ACCEPTED,
                    DeliveryRequest.promoter_id.is_(None),
                    DeliveryRequest.route_id.is_(None),
                    DeliveryRequest.escalated_at.is_(None),
                    DeliveryRequest.picked_up_at.is_(None),
                )
            )
        )

    def order_ids_for(self, request_ids: Collection[UUID]) -> dict[UUID, UUID]:
        rows = self._db.execute(
            select(DeliveryRequest.id, DeliveryRequest.order_id).where(
                DeliveryRequest.id.in_(request_ids)
            )
        )
        return {request_id: order_id for request_id, order_id in rows}

    def latest_for_order(self, order_id: UUID) -> DeliveryRequest | None:
        return self._db.scalar(
            select(DeliveryRequest)
            .where(DeliveryRequest.order_id == order_id)
            .order_by(DeliveryRequest.created_at.desc())
            .limit(1)
        )

    def list_for_promoter(
        self, promoter_id: UUID, statuses: Collection[DeliveryRequestStatus]
    ) -> list[DeliveryRequest]:
        own = and_(DeliveryRequest.promoter_id == promoter_id, DeliveryRequest.status.in_(statuses))
        conditions = [own]
        if DeliveryRequestStatus.REQUESTED in statuses:
            conditions.append(
                and_(
                    DeliveryRequest.promoter_id.is_(None),
                    DeliveryRequest.escalated_at.is_not(None),
                    DeliveryRequest.status == DeliveryRequestStatus.REQUESTED,
                    or_(
                        DeliveryRequest.passed_over_promoter_id.is_(None),
                        DeliveryRequest.passed_over_promoter_id != promoter_id,
                    ),
                    exists().where(
                        DeliveryRoute.user_id == promoter_id,
                        DeliveryRoute.is_active.is_(True),
                        route_covers_order(Order.shipping_location),
                        DeliverySettings.user_id == DeliveryRoute.user_id,
                        or_(
                            and_(
                                DeliveryRequest.option == DeliveryOption.INSTANT,
                                DeliverySettings.instant_fee.is_not(None),
                            ),
                            and_(
                                DeliveryRequest.option == DeliveryOption.ROUTE,
                                DeliverySettings.route_fee.is_not(None),
                            ),
                        ),
                    ),
                )
            )
        return list(
            self._db.scalars(
                select(DeliveryRequest)
                .join(Order, Order.id == DeliveryRequest.order_id)
                .where(or_(*conditions))
                .order_by(DeliveryRequest.created_at.desc())
            )
        )

    def route_covers_order(self, route_id: UUID, order_id: UUID) -> bool:
        return bool(
            self._db.scalar(
                select(
                    exists().where(
                        DeliveryRoute.id == route_id,
                        Order.id == order_id,
                        route_covers_order(Order.shipping_location),
                    )
                )
            )
        )

    def list_overdue(self, now: datetime) -> list[DeliveryRequest]:
        return list(
            self._db.scalars(
                select(DeliveryRequest)
                .where(
                    DeliveryRequest.status == DeliveryRequestStatus.REQUESTED,
                    DeliveryRequest.expires_at < now,
                    ~_partner_matched(),
                )
                .with_for_update(skip_locked=True)
            )
        )

    def list_accepted_stops(self, route_id: UUID, delivery_date: date) -> list[DeliveryRequest]:
        return list(
            self._db.scalars(
                select(DeliveryRequest)
                .where(
                    DeliveryRequest.route_id == route_id,
                    DeliveryRequest.delivery_date == delivery_date,
                    DeliveryRequest.status == DeliveryRequestStatus.ACCEPTED,
                )
                .order_by(DeliveryRequest.decided_at)
            )
        )

    def list_for_courier(
        self,
        courier_id: UUID,
        status: DeliveryRequestStatus | None,
        date_from: date | None,
        date_to: date | None,
    ) -> list[DeliveryRequest]:
        query = self._courier_requests(courier_id)
        if status is not None:
            query = query.where(DeliveryRequest.status == status)
        if date_from is not None:
            query = query.where(DeliveryRequest.delivery_date >= date_from)
        if date_to is not None:
            query = query.where(DeliveryRequest.delivery_date <= date_to)
        return list(
            self._db.scalars(
                query.order_by(DeliveryRequest.delivery_date, DeliveryRequest.created_at)
            )
        )

    def get_for_courier(self, request_id: UUID, courier_id: UUID) -> DeliveryRequest | None:
        query = self._courier_requests(courier_id).where(DeliveryRequest.id == request_id)
        return self._db.scalars(query).first()

    def _courier_requests(self, courier_id: UUID) -> Select[Any]:
        return select(DeliveryRequest).where(DeliveryRequest.courier_id == courier_id)

    def count_open_on_route(self, route_id: UUID) -> int:
        return (
            self._db.scalar(
                select(func.count())
                .select_from(DeliveryRequest)
                .where(
                    DeliveryRequest.route_id == route_id,
                    DeliveryRequest.status.in_(OPEN_ROUTE_STATUSES),
                )
            )
            or 0
        )

    def list_open_on_route_from(self, route_id: UUID, from_date: date) -> list[DeliveryRequest]:
        return list(
            self._db.scalars(
                select(DeliveryRequest).where(
                    DeliveryRequest.route_id == route_id,
                    DeliveryRequest.delivery_date >= from_date,
                    DeliveryRequest.status == DeliveryRequestStatus.ACCEPTED,
                )
            )
        )

    def list_stops(self, route_id: UUID, delivery_date: date) -> list[DeliveryRequest]:
        return list(
            self._db.scalars(
                select(DeliveryRequest)
                .where(
                    DeliveryRequest.route_id == route_id,
                    DeliveryRequest.delivery_date == delivery_date,
                    DeliveryRequest.status.in_(ACTIVE_REQUEST_STATUSES),
                )
                .order_by(DeliveryRequest.created_at)
            )
        )

    def route_positions(
        self, route_id: UUID, delivery_date: date, statuses: Collection[DeliveryRequestStatus]
    ) -> list[tuple[DeliveryRequest, float | None]]:
        position = func.ST_LineLocatePoint(coverage_path(), Order.shipping_location)
        rows = self._db.execute(
            select(DeliveryRequest, position)
            .join(Order, Order.id == DeliveryRequest.order_id)
            .join(DeliveryRoute, DeliveryRoute.id == DeliveryRequest.route_id)
            .where(
                DeliveryRequest.route_id == route_id,
                DeliveryRequest.delivery_date == delivery_date,
                DeliveryRequest.status.in_(statuses),
            )
        )
        return [
            (request, float(fraction) if fraction is not None else None)
            for request, fraction in rows
        ]

    def route_attempted_positions(
        self, route_id: UUID, attempt_day: date
    ) -> list[tuple[DeliveryRequest, float | None, datetime]]:
        start = datetime.combine(attempt_day, time.min)
        position = func.ST_LineLocatePoint(coverage_path(), Order.shipping_location)
        attempted_at = func.max(DeliveryAttempt.attempted_at)
        rows = self._db.execute(
            select(DeliveryRequest, position, attempted_at)
            .join(Order, Order.id == DeliveryRequest.order_id)
            .join(DeliveryRoute, DeliveryRoute.id == DeliveryRequest.route_id)
            .join(DeliveryAttempt, DeliveryAttempt.delivery_request_id == DeliveryRequest.id)
            .where(
                DeliveryRequest.route_id == route_id,
                DeliveryRequest.delivery_date != attempt_day,
                DeliveryAttempt.attempted_at >= start,
                DeliveryAttempt.attempted_at < start + timedelta(days=1),
            )
            .group_by(DeliveryRequest.id, Order.id, DeliveryRoute.id)
        )
        return [
            (request, float(fraction) if fraction is not None else None, at)
            for request, fraction, at in rows
        ]

    def count_rescheduled_attempts_by_courier(
        self, courier_id: UUID, start: datetime | None, end: datetime | None
    ) -> int:
        query = (
            select(func.count())
            .select_from(DeliveryAttempt)
            .join(DeliveryRequest, DeliveryRequest.id == DeliveryAttempt.delivery_request_id)
            .where(
                DeliveryAttempt.courier_id == courier_id,
                func.date(DeliveryAttempt.attempted_at) != DeliveryRequest.delivery_date,
            )
        )
        if start is not None:
            query = query.where(DeliveryAttempt.attempted_at >= start)
        if end is not None:
            query = query.where(DeliveryAttempt.attempted_at < end)
        return self._db.scalar(query) or 0

    def list_cash_collected_by_courier(
        self, courier_id: UUID, start: datetime | None, end: datetime | None
    ) -> list[DeliveryRequest]:
        return self._cash_collected(DeliveryRequest.delivered_by_id == courier_id, start, end)

    def list_cash_collected_for_promoter(
        self, promoter_id: UUID, start: datetime | None, end: datetime | None
    ) -> list[DeliveryRequest]:
        return self._cash_collected(DeliveryRequest.promoter_id == promoter_id, start, end)

    def _cash_collected(
        self, scope: ColumnElement[bool], start: datetime | None, end: datetime | None
    ) -> list[DeliveryRequest]:
        query = select(DeliveryRequest).where(scope, DeliveryRequest.cash_collected_at.is_not(None))
        if start is not None:
            query = query.where(DeliveryRequest.cash_collected_at >= start)
        if end is not None:
            query = query.where(DeliveryRequest.cash_collected_at < end)
        return list(self._db.scalars(query.order_by(DeliveryRequest.cash_collected_at)))

    def list_cash_in_hand_of_courier(self, courier_id: UUID) -> list[DeliveryRequest]:
        return self._cash_in_hand(DeliveryRequest.delivered_by_id == courier_id)

    def list_cash_in_hand_for_promoter(self, promoter_id: UUID) -> list[DeliveryRequest]:
        return self._cash_in_hand(
            DeliveryRequest.promoter_id == promoter_id,
            DeliveryRequest.delivered_by_id != promoter_id,
        )

    def instant_cash_in_hand(self, courier_ids: Collection[UUID]) -> dict[UUID, Decimal]:
        statement = (
            select(
                DeliveryRequest.delivered_by_id,
                func.sum(DeliveryRequest.cash_collected_amount),
            )
            .where(
                DeliveryRequest.delivered_by_id.in_(courier_ids),
                DeliveryRequest.option == DeliveryOption.INSTANT,
                DeliveryRequest.cash_collected_amount.is_not(None),
                DeliveryRequest.cash_handover_id.is_(None),
            )
            .group_by(DeliveryRequest.delivered_by_id)
        )
        return {
            courier_id: total
            for courier_id, total in self._db.execute(statement)
            if courier_id is not None and total is not None
        }

    def lock_cash_in_hand(self, promoter_id: UUID, courier_id: UUID) -> list[DeliveryRequest]:
        return self._cash_in_hand(
            DeliveryRequest.promoter_id == promoter_id,
            DeliveryRequest.delivered_by_id == courier_id,
            lock=True,
        )

    def _cash_in_hand(
        self, *scope: ColumnElement[bool], lock: bool = False
    ) -> list[DeliveryRequest]:
        query = (
            select(DeliveryRequest)
            .where(
                *scope,
                DeliveryRequest.cash_collected_at.is_not(None),
                DeliveryRequest.cash_handover_id.is_(None),
            )
            .order_by(DeliveryRequest.cash_collected_at)
        )
        if lock:
            query = query.with_for_update()
        return list(self._db.scalars(query))

    def list_held_for_order(self, order_id: UUID) -> list[DeliveryRequest]:
        return list(
            self._db.scalars(
                select(DeliveryRequest).where(
                    DeliveryRequest.order_id == order_id,
                    DeliveryRequest.status == DeliveryRequestStatus.AWAITING_PAYMENT,
                )
            )
        )

    def list_active_for_order(self, order_id: UUID) -> list[DeliveryRequest]:
        return list(
            self._db.scalars(
                select(DeliveryRequest).where(
                    DeliveryRequest.order_id == order_id,
                    DeliveryRequest.status.in_(ACTIVE_REQUEST_STATUSES),
                )
                .with_for_update()
                .execution_options(populate_existing=True)
            )
        )

    def courier_cancellation_counts(
        self, courier_ids: Collection[UUID], since: datetime
    ) -> dict[UUID, int]:
        statement = (
            select(DeliveryRequest.courier_id, func.count())
            .where(
                DeliveryRequest.courier_id.in_(courier_ids),
                DeliveryRequest.courier_cancelled_at >= since,
            )
            .group_by(DeliveryRequest.courier_id)
        )
        return {
            courier_id: count
            for courier_id, count in self._db.execute(statement)
            if courier_id is not None
        }

    def distance_km(
        self, start: tuple[float, float], end: tuple[float, float]
    ) -> float:
        meters = self._db.scalar(
            select(
                func.ST_Distance(
                    as_geography(point_from_coordinates(*start)),
                    as_geography(point_from_coordinates(*end)),
                )
            )
        )
        return float(meters or 0) / METERS_PER_KM
