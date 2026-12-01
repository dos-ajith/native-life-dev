import sys
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.delivery_request import DeliveryRequest, DeliveryRequestStatus
from app.repositories.delivery_request_repository import DeliveryRequestRepository
from app.schemas.courier import RouteState
from app.schemas.stop_state import StopState

FINISHED_STOP_STATUSES = frozenset({DeliveryRequestStatus.DELIVERED, DeliveryRequestStatus.FAILED})
SEQUENCED_STOP_STATUSES = FINISHED_STOP_STATUSES | {DeliveryRequestStatus.ACCEPTED}
UNNUMBERED_LAST = sys.maxsize
STATE_BY_STATUS = {
    DeliveryRequestStatus.REQUESTED: StopState.PENDING,
    DeliveryRequestStatus.ACCEPTED: StopState.OPEN,
    DeliveryRequestStatus.DELIVERED: StopState.DELIVERED,
    DeliveryRequestStatus.FAILED: StopState.FAILED,
}


@dataclass(frozen=True)
class StopPosition:
    request_id: UUID
    status: DeliveryRequestStatus
    finished_at: datetime | None
    fraction: float | None
    created_at: datetime
    attempted_at: datetime | None = None


@dataclass(frozen=True)
class StopNumber:
    number: int
    count: int


def _finished_at(request: DeliveryRequest) -> datetime | None:
    if request.status == DeliveryRequestStatus.DELIVERED:
        return request.delivered_at
    if request.status == DeliveryRequestStatus.FAILED:
        return request.decided_at
    return None


def position_of(
    request: DeliveryRequest, fraction: float | None, attempted_at: datetime | None = None
) -> StopPosition:
    return StopPosition(
        request_id=request.id,
        status=request.status,
        finished_at=attempted_at or _finished_at(request),
        fraction=fraction,
        created_at=request.created_at,
        attempted_at=attempted_at,
    )


def is_finished(stop: StopPosition) -> bool:
    return stop.attempted_at is not None or stop.status in FINISHED_STOP_STATUSES


def stop_state(stop: StopPosition) -> StopState:
    if stop.attempted_at is not None:
        return StopState.ATTEMPTED
    return STATE_BY_STATUS[stop.status]


def ordered_stops(stops: Iterable[StopPosition]) -> list[StopPosition]:
    stops = list(stops)
    finished = sorted(
        (stop for stop in stops if is_finished(stop)),
        key=lambda stop: (stop.finished_at or stop.created_at, stop.created_at),
    )
    remaining = sorted(
        (stop for stop in stops if not is_finished(stop)),
        key=lambda stop: (stop.fraction is None, stop.fraction or 0.0, stop.created_at),
    )
    return finished + remaining


def stop_numbers(stops: Iterable[StopPosition]) -> dict[UUID, StopNumber]:
    ordered = ordered_stops(stops)
    return {
        stop.request_id: StopNumber(number=index, count=len(ordered))
        for index, stop in enumerate(ordered, start=1)
    }


def route_state(stops: Iterable[StopPosition], running: bool) -> RouteState:
    if running:
        return RouteState.IN_PROGRESS
    if all(is_finished(stop) for stop in stops):
        return RouteState.COMPLETED
    return RouteState.NOT_STARTED


class StopSequencer:
    def __init__(self, db: Session) -> None:
        self._requests = DeliveryRequestRepository(db)

    def positions(self, route_id: UUID, delivery_date: date) -> list[StopPosition]:
        return [position for _, position in self.stop_rows(route_id, delivery_date)]

    def stop_rows(
        self, route_id: UUID, delivery_date: date
    ) -> list[tuple[DeliveryRequest, StopPosition]]:
        scheduled = [
            (request, position_of(request, fraction))
            for request, fraction in self._requests.route_positions(
                route_id, delivery_date, SEQUENCED_STOP_STATUSES
            )
        ]
        attempted = [
            (request, position_of(request, fraction, attempted_at))
            for request, fraction, attempted_at in self._requests.route_attempted_positions(
                route_id, delivery_date
            )
        ]
        requests = {request.id: request for request, _ in scheduled + attempted}
        ordered = ordered_stops(position for _, position in scheduled + attempted)
        return [(requests[position.request_id], position) for position in ordered]

    def numbers_for(self, requests: Iterable[DeliveryRequest]) -> dict[UUID, StopNumber]:
        days = {
            (request.route_id, request.delivery_date)
            for request in requests
            if request.route_id is not None
        }
        numbers: dict[UUID, StopNumber] = {}
        for route_id, delivery_date in days:
            if route_id is not None:
                numbers.update(stop_numbers(self.positions(route_id, delivery_date)))
        return numbers
