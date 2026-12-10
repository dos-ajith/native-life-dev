import enum
from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import Enum, ForeignKey, Index, Numeric, Text, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.delivery_request import DISTANCE_KM_PRECISION, DISTANCE_KM_SCALE
from app.models.delivery_vehicle import DeliveryVehicle

if TYPE_CHECKING:
    from app.models.user import User

RUNNING = text("finished_at IS NULL")


class RouteRunStatus(enum.StrEnum):
    OFFERING = "offering"
    UNASSIGNED = "unassigned"
    ASSIGNED = "assigned"
    RUNNING = "running"
    FINISHED = "finished"
    EXPIRED = "expired"


class DeliveryRouteRun(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "delivery_route_runs"
    __table_args__ = (
        Index(
            "uq_delivery_route_runs_one_running_per_route",
            "route_id",
            unique=True,
            postgresql_where=RUNNING,
        ),
        Index(
            "uq_delivery_route_runs_one_running_per_courier",
            "courier_id",
            unique=True,
            postgresql_where=RUNNING,
        ),
    )

    route_id: Mapped[UUID] = mapped_column(ForeignKey("delivery_routes.id", ondelete="CASCADE"))
    courier_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), default=None
    )
    vehicle_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("delivery_vehicles.id", ondelete="SET NULL"), default=None
    )
    status: Mapped[RouteRunStatus] = mapped_column(
        Enum(
            RouteRunStatus,
            name="route_run_status",
            native_enum=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        default=RouteRunStatus.OFFERING,
    )
    run_date: Mapped[date]
    started_at: Mapped[datetime | None] = mapped_column(default=None)
    finished_at: Mapped[datetime | None] = mapped_column(default=None)
    finish_overridden_by_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), default=None
    )
    finish_override_reason: Mapped[str | None] = mapped_column(Text(), default=None)
    distance_km: Mapped[Decimal | None] = mapped_column(
        Numeric(DISTANCE_KM_PRECISION, DISTANCE_KM_SCALE), default=None
    )

    vehicle: Mapped[DeliveryVehicle | None] = relationship()
    courier: Mapped["User | None"] = relationship(foreign_keys=[courier_id])
