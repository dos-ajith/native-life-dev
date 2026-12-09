from uuid import UUID

from sqlalchemy.orm import Session

from app.core.permissions import ADMIN_ROLE_SLUGS, RoleSlug
from app.models.user import User
from app.models.user_native_place import NativePlaceSlot
from app.repositories.gis_village_repository import GisVillageRepository
from app.repositories.user_native_place_repository import UserNativePlaceRepository
from app.services.authorization_service import is_super_admin

VILLAGE_SCOPED_ROLE_SLUGS = frozenset({RoleSlug.PROMOTER, RoleSlug.DELIVERY_PARTNER})


def holds_admin_role(user: User) -> bool:
    return any(role.slug in ADMIN_ROLE_SLUGS for role in user.roles)


def is_village_scoped(actor: User) -> bool:
    return not is_super_admin(actor) and any(
        role.slug == RoleSlug.NATIVE_ADMIN for role in actor.roles
    )


class RoleManagementScope:
    def __init__(self, db: Session) -> None:
        self._villages = GisVillageRepository(db)
        self._places = UserNativePlaceRepository(db)

    def village_of(self, actor: User) -> UUID | None:
        return self._villages.get_id_by_native_admin(actor.id)

    def covers(self, actor: User, target: User) -> bool:
        if actor.id == target.id or holds_admin_role(target):
            return False
        if not is_village_scoped(actor):
            return True
        village_id = self.village_of(actor)
        place = self._places.get_by_slot(target.id, NativePlaceSlot.PRIMARY)
        return village_id is not None and place is not None and place.village_id == village_id

    @staticmethod
    def allows_role(actor: User, role_slug: str) -> bool:
        return not is_village_scoped(actor) or role_slug in VILLAGE_SCOPED_ROLE_SLUGS
