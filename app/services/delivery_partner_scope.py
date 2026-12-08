from uuid import UUID

from sqlalchemy.orm import Session

from app.models.user import User
from app.models.user_native_place import NativePlaceSlot
from app.repositories.gis_village_repository import GisVillageRepository
from app.repositories.user_native_place_repository import UserNativePlaceRepository
from app.services.authorization_service import is_super_admin


class DeliveryPartnerScope:
    def __init__(self, db: Session) -> None:
        self._villages = GisVillageRepository(db)
        self._places = UserNativePlaceRepository(db)

    def village_of(self, reviewer: User) -> UUID | None:
        return self._villages.get_id_by_native_admin(reviewer.id)

    def covers(self, reviewer: User, partner_id: UUID) -> bool:
        if is_super_admin(reviewer):
            return True
        village_id = self.village_of(reviewer)
        return village_id is not None and village_id == self._primary_village_id(partner_id)

    def native_admin_of(self, partner_id: UUID) -> UUID | None:
        village_id = self._primary_village_id(partner_id)
        if village_id is None:
            return None
        village = self._villages.get_by_id_without_geometry(village_id)
        return village.native_admin_id if village is not None else None

    def _primary_village_id(self, user_id: UUID) -> UUID | None:
        place = self._places.get_by_slot(user_id, NativePlaceSlot.PRIMARY)
        return place.village_id if place is not None else None
