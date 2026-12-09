from uuid import UUID

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.core.permissions import RoleSlug
from app.models.delivery_route_run import DeliveryRouteRun
from app.models.delivery_vehicle import DeliveryVehicle, VehicleVerificationStatus
from app.models.role import Role
from app.models.user import User
from app.models.user_has_role import UserRoleAssignment
from app.models.user_native_place import NativePlaceSlot, UserNativePlace
from app.schemas.pagination import PaginationParams


class DeliveryVehicleRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def get_by_id(self, vehicle_id: UUID) -> DeliveryVehicle | None:
        return self._db.get(DeliveryVehicle, vehicle_id)

    def list_by_user(self, user_id: UUID) -> list[DeliveryVehicle]:
        stmt = (
            select(DeliveryVehicle)
            .where(DeliveryVehicle.user_id == user_id)
            .order_by(DeliveryVehicle.created_at)
        )
        return list(self._db.scalars(stmt))

    def list_by_users(self, user_ids: list[UUID]) -> list[DeliveryVehicle]:
        stmt = (
            select(DeliveryVehicle)
            .where(DeliveryVehicle.user_id.in_(user_ids))
            .order_by(DeliveryVehicle.created_at)
        )
        return list(self._db.scalars(stmt))

    def list_for_review(
        self,
        verification_status: VehicleVerificationStatus,
        params: PaginationParams,
        village_id: UUID | None,
    ) -> tuple[list[DeliveryVehicle], int]:
        stmt = self._of_partners(village_id).where(
            DeliveryVehicle.verification_status == verification_status
        )
        total = self._db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
        page = (
            stmt.order_by(DeliveryVehicle.updated_at, DeliveryVehicle.id)
            .offset((params.page - 1) * params.page_size)
            .limit(params.page_size)
        )
        return list(self._db.scalars(page)), total

    def get_of_partner(self, vehicle_id: UUID, village_id: UUID | None) -> DeliveryVehicle | None:
        return self._db.scalar(
            self._of_partners(village_id).where(DeliveryVehicle.id == vehicle_id)
        )

    def lock(self, vehicle: DeliveryVehicle) -> None:
        self._db.refresh(vehicle, with_for_update=True)

    @staticmethod
    def _of_partners(village_id: UUID | None) -> Select[DeliveryVehicle]:
        stmt = select(DeliveryVehicle).where(
            DeliveryVehicle.user_id.in_(
                select(UserRoleAssignment.user_id)
                .join(Role, Role.id == UserRoleAssignment.role_id)
                .join(User, User.id == UserRoleAssignment.user_id)
                .where(
                    Role.slug == RoleSlug.DELIVERY_PARTNER,
                    UserRoleAssignment.verified_at.is_not(None),
                    User.deleted_at.is_(None),
                )
            )
        )
        if village_id is None:
            return stmt
        return stmt.where(
            DeliveryVehicle.user_id.in_(
                select(UserNativePlace.user_id).where(
                    UserNativePlace.village_id == village_id,
                    UserNativePlace.slot == NativePlaceSlot.PRIMARY,
                )
            )
        )

    def is_used_by_open_run(self, vehicle_id: UUID) -> bool:
        return (
            self._db.scalar(
                select(DeliveryRouteRun.id)
                .where(
                    DeliveryRouteRun.vehicle_id == vehicle_id,
                    DeliveryRouteRun.finished_at.is_(None),
                )
                .limit(1)
            )
            is not None
        )

    def add(self, vehicle: DeliveryVehicle) -> DeliveryVehicle:
        self._db.add(vehicle)
        self._db.flush()
        return vehicle

    def delete(self, vehicle: DeliveryVehicle) -> None:
        self._db.delete(vehicle)

    def commit(self) -> None:
        self._db.commit()
