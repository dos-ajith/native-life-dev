from datetime import date, datetime
from uuid import UUID

from sqlalchemy import ForeignKey, Index, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.delivery_vehicle import DeliveryVehicle

RUNNING = text("finished_at IS NULL")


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
    run_date: Mapped[date]
    started_at: Mapped[datetime]
    finished_at: Mapped[datetime | None] = mapped_column(default=None)

    vehicle: Mapped[DeliveryVehicle | None] = relationship()
