from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.permissions import RoleSlug
from app.models.business import Business
from app.models.deal import Deal
from app.models.promoter_location import PromoterLocation
from app.models.role import Role
from app.models.user import User, UserStatus
from app.models.user_has_role import UserRoleAssignment
from app.repositories.spatial import METERS_PER_KM, as_geography


class PromoterLocationRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def get_by_user(self, user_id: UUID) -> PromoterLocation | None:
        return self._db.scalar(select(PromoterLocation).where(PromoterLocation.user_id == user_id))

    def distances_to_deal_km(self, deal_id: UUID, max_distance_km: int) -> dict[UUID, float]:
        promoter_point = as_geography(PromoterLocation.location)
        hub_point = func.coalesce(Business.location, Deal.pickup_point)
        hub = as_geography(hub_point)
        statement = (
            select(
                PromoterLocation.user_id,
                func.ST_Distance(promoter_point, hub) / METERS_PER_KM,
            )
            .join(User, User.id == PromoterLocation.user_id)
            .join(UserRoleAssignment, UserRoleAssignment.user_id == User.id)
            .join(Role, Role.id == UserRoleAssignment.role_id)
            .join(Deal, Deal.id == deal_id)
            .outerjoin(Business, Business.id == Deal.participating_business_id)
            .where(
                Role.slug == RoleSlug.PROMOTER,
                UserRoleAssignment.verified_at.is_not(None),
                User.status == UserStatus.ACTIVE,
                User.deleted_at.is_(None),
                User.id != Deal.created_by,
                hub_point.is_not(None),
                func.ST_DWithin(promoter_point, hub, max_distance_km * METERS_PER_KM),
            )
        )
        return {user_id: float(distance) for user_id, distance in self._db.execute(statement)}

    def add(self, location: PromoterLocation) -> PromoterLocation:
        self._db.add(location)
        self._db.flush()
        return location

    def refresh(self, location: PromoterLocation) -> None:
        self._db.refresh(location)

    def commit(self) -> None:
        self._db.commit()
