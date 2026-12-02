import enum
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from functools import lru_cache
from uuid import UUID

from app.core.config import get_settings


class PointVerdict(enum.StrEnum):
    ACCEPTED = "accepted"
    TOO_FREQUENT = "too_frequent"
    STALE = "stale"


@dataclass(frozen=True)
class LivePoint:
    latitude: float
    longitude: float
    accuracy_m: float | None
    recorded_at: datetime


@dataclass(frozen=True)
class Recipient:
    customer_id: UUID
    order_id: UUID


@dataclass(frozen=True)
class RouteAudience:
    courier_id: UUID
    promoter_id: UUID
    recipients: tuple[Recipient, ...]
    loaded_at: float


@dataclass(frozen=True)
class Offer:
    verdict: PointVerdict
    write_due: bool


@dataclass
class _RoutePoint:
    point: LivePoint
    accepted_at: float
    written_at: float | None


class LiveLocationStore:
    def __init__(
        self,
        min_interval_seconds: float,
        write_interval_seconds: float,
        audience_ttl_seconds: float,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._min_interval = min_interval_seconds
        self._write_interval = write_interval_seconds
        self._audience_ttl = audience_ttl_seconds
        self._clock = clock
        self._lock = threading.Lock()
        self._points: dict[UUID, _RoutePoint] = {}
        self._audiences: dict[UUID, RouteAudience] = {}

    def audience(self, route_id: UUID) -> RouteAudience | None:
        with self._lock:
            audience = self._audiences.get(route_id)
            if audience is None or self._clock() - audience.loaded_at > self._audience_ttl:
                return None
            return audience

    def remember_audience(
        self,
        route_id: UUID,
        courier_id: UUID,
        promoter_id: UUID,
        recipients: tuple[Recipient, ...],
    ) -> RouteAudience:
        audience = RouteAudience(courier_id, promoter_id, recipients, self._clock())
        with self._lock:
            self._audiences[route_id] = audience
        return audience

    def offer(self, route_id: UUID, point: LivePoint) -> Offer:
        now = self._clock()
        with self._lock:
            current = self._points.get(route_id)
            if current is not None and point.recorded_at <= current.point.recorded_at:
                return Offer(PointVerdict.STALE, write_due=False)
            if current is not None and now - current.accepted_at < self._min_interval:
                return Offer(PointVerdict.TOO_FREQUENT, write_due=False)
            written_at = current.written_at if current is not None else None
            self._points[route_id] = _RoutePoint(point, now, written_at)
            write_due = written_at is None or now - written_at >= self._write_interval
            return Offer(PointVerdict.ACCEPTED, write_due)

    def mark_written(self, route_id: UUID) -> None:
        with self._lock:
            current = self._points.get(route_id)
            if current is not None:
                current.written_at = self._clock()

    def latest(self, route_id: UUID) -> LivePoint | None:
        with self._lock:
            current = self._points.get(route_id)
            return current.point if current is not None else None

    def forget(self, route_id: UUID) -> None:
        with self._lock:
            self._points.pop(route_id, None)
            self._audiences.pop(route_id, None)


@lru_cache
def get_live_location_store() -> LiveLocationStore:
    settings = get_settings()
    return LiveLocationStore(
        min_interval_seconds=settings.delivery_location_min_interval_seconds,
        write_interval_seconds=settings.delivery_location_db_write_seconds,
        audience_ttl_seconds=settings.delivery_location_access_cache_seconds,
    )
