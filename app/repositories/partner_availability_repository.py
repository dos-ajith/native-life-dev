from collections.abc import Collection
from datetime import datetime
from uuid import UUID

from sqlalchemy import ColumnElement, and_, exists, func, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import InstrumentedAttribute, Session

from app.core.permissions import RoleSlug
from app.models.delivery_request import DeliveryRequest, DeliveryRequestStatus
from app.models.delivery_route_run import DeliveryRouteRun
from app.models.delivery_vehicle import DeliveryVehicle, VehicleVerificationStatus
from app.models.offer import Offer, OfferKind, OfferStatus
from app.models.order import DeliveryOption
from app.models.partner_availability import PartnerAvailability
from app.models.role import Role
from app.models.user import User, UserStatus
from app.models.user_has_role import UserRoleAssignment
from app.models.user_native_place import UserNativePlace
from app.repositories.delivery_partner_suspension_repository import is_suspended
from app.repositories.spatial import METERS_PER_KM, as_geography, point_from_coordinates

OFFERING_LOCK = "delivery_partner_offering"


def _online(stale_before: datetime) -> ColumnElement[bool]:
    return and_(
        PartnerAvailability.is_online,
        PartnerAvailability.location_updated_at >= stale_before,
    )


def has_online_partner(
    user_id: InstrumentedAttribute[UUID], stale_before: datetime
) -> ColumnElement[bool]:
    return exists().where(PartnerAvailability.user_id == user_id, _online(stale_before))


def _on_a_job() -> ColumnElement[bool]:
    running_route = exists().where(
        DeliveryRouteRun.courier_id == PartnerAvailability.user_id,
        DeliveryRouteRun.finished_at.is_(None),
    )
    instant_order = exists().where(
        DeliveryRequest.courier_id == PartnerAvailability.user_id,
        DeliveryRequest.option == DeliveryOption.INSTANT,
        DeliveryRequest.status == DeliveryRequestStatus.ACCEPTED,
    )
    parcel_to_return = exists().where(
        DeliveryRequest.courier_id == PartnerAvailability.user_id,
        DeliveryRequest.option == DeliveryOption.INSTANT,
        DeliveryRequest.status == DeliveryRequestStatus.FAILED,
        DeliveryRequest.picked_up_at.is_not(None),
        DeliveryRequest.returned_at.is_(None),
    )
    return or_(running_route, instant_order, parcel_to_return)


def _has_a_pending_delivery_offer() -> ColumnElement[bool]:
    return exists().where(
        Offer.candidate_id == PartnerAvailability.user_id,
        Offer.kind.in_((OfferKind.INSTANT_DELIVERY, OfferKind.ROUTE_RUN)),
        Offer.status == OfferStatus.PENDING,
    )


class PartnerAvailabilityRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def get_by_user(self, user_id: UUID) -> PartnerAvailability | None:
        return self._db.scalar(
            select(PartnerAvailability).where(PartnerAvailability.user_id == user_id)
        )

    def save_online(
        self,
        user_id: UUID,
        vehicle_id: UUID,
        latitude: float,
        longitude: float,
        now: datetime,
    ) -> None:
        values = {
            "vehicle_id": vehicle_id,
            "is_online": True,
            "location": point_from_coordinates(latitude, longitude),
            "location_updated_at": now,
            "online_since": now,
        }
        self._db.execute(
            insert(PartnerAvailability)
            .values(user_id=user_id, **values)
            .on_conflict_do_update(
                index_elements=[PartnerAvailability.user_id],
                set_={**values, "updated_at": now},
            )
        )

    def move(
        self,
        user_id: UUID,
        latitude: float,
        longitude: float,
        now: datetime,
        stale_before: datetime,
    ) -> bool:
        moved = self._db.scalar(
            update(PartnerAvailability)
            .where(PartnerAvailability.user_id == user_id, _online(stale_before))
            .values(
                location=point_from_coordinates(latitude, longitude),
                location_updated_at=now,
            )
            .returning(PartnerAvailability.id)
        )
        return moved is not None

    def take_stale_offline(self, stale_before: datetime) -> list[tuple[UUID, UUID]]:
        rows = self._db.execute(
            update(PartnerAvailability)
            .where(
                PartnerAvailability.is_online,
                PartnerAvailability.location_updated_at < stale_before,
            )
            .values(is_online=False)
            .returning(PartnerAvailability.id, PartnerAvailability.user_id)
        )
        return [(row.id, row.user_id) for row in rows]

    def free_distances_km(
        self,
        latitude: float,
        longitude: float,
        radius_km: int,
        stale_before: datetime,
        native_village_id: UUID | None = None,
    ) -> dict[UUID, float]:
        location = as_geography(PartnerAvailability.location)
        target = as_geography(point_from_coordinates(latitude, longitude))
        statement = (
            select(PartnerAvailability.user_id, func.ST_Distance(location, target) / METERS_PER_KM)
            .join(User, User.id == PartnerAvailability.user_id)
            .join(UserRoleAssignment, UserRoleAssignment.user_id == User.id)
            .join(Role, Role.id == UserRoleAssignment.role_id)
            .join(DeliveryVehicle, DeliveryVehicle.id == PartnerAvailability.vehicle_id)
            .where(
                _online(stale_before),
                ~_on_a_job(),
                ~is_suspended(PartnerAvailability.user_id),
                ~_has_a_pending_delivery_offer(),
                Role.slug == RoleSlug.DELIVERY_PARTNER,
                UserRoleAssignment.verified_at.is_not(None),
                User.status == UserStatus.ACTIVE,
                User.deleted_at.is_(None),
                DeliveryVehicle.is_active,
                DeliveryVehicle.verification_status == VehicleVerificationStatus.VERIFIED,
                func.ST_DWithin(location, target, radius_km * METERS_PER_KM),
            )
        )
        if native_village_id is not None:
            statement = statement.where(
                exists().where(
                    UserNativePlace.user_id == PartnerAvailability.user_id,
                    UserNativePlace.village_id == native_village_id,
                )
            )
        return {user_id: float(distance) for user_id, distance in self._db.execute(statement)}

    def is_on_a_job(self, user_id: UUID) -> bool:
        return bool(
            self._db.scalar(
                select(
                    exists().where(PartnerAvailability.user_id == user_id, _on_a_job())
                )
            )
        )

    def take_offline(self, user_id: UUID) -> None:
        self._db.execute(
            update(PartnerAvailability)
            .where(PartnerAvailability.user_id == user_id, PartnerAvailability.is_online)
            .values(is_online=False)
        )

    def online_user_ids(self, user_ids: Collection[UUID], stale_before: datetime) -> set[UUID]:
        return self._user_ids(user_ids, _online(stale_before))

    def user_ids_on_a_job(self, user_ids: Collection[UUID]) -> set[UUID]:
        return self._user_ids(user_ids, _on_a_job())

    def _user_ids(self, user_ids: Collection[UUID], condition: ColumnElement[bool]) -> set[UUID]:
        return set(
            self._db.scalars(
                select(PartnerAvailability.user_id).where(
                    PartnerAvailability.user_id.in_(user_ids), condition
                )
            )
        )

    def lock_offering(self) -> None:
        self._db.execute(select(func.pg_advisory_xact_lock(func.hashtext(OFFERING_LOCK))))

    def commit(self) -> None:
        self._db.commit()
