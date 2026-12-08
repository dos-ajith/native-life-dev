from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.models.promoter_location import PromoterLocation
from app.models.user import User
from app.repositories.promoter_location_repository import PromoterLocationRepository
from app.repositories.spatial import point_from_coordinates
from app.schemas.promoter_location import PromoterLocationSave
from app.services.activity_log_service import ActivityLogService

ENTITY_TYPE = "promoter_location"


class PromoterLocationService:
    def __init__(self, db: Session) -> None:
        self._locations = PromoterLocationRepository(db)
        self._activity_logs = ActivityLogService(db)

    def get_mine(self, actor: User) -> PromoterLocation | None:
        return self._locations.get_by_user(actor.id)

    def save(self, payload: PromoterLocationSave, actor: User) -> PromoterLocation:
        point = point_from_coordinates(payload.latitude, payload.longitude)
        location = self._locations.get_by_user(actor.id)
        created = location is None
        if location is None:
            location = self._locations.add(
                PromoterLocation(user_id=actor.id, label=payload.label, location=point)
            )
        else:
            location.label = payload.label
            location.location = point
        self._locations.commit()
        self._locations.refresh(location)
        self._activity_logs.log(
            actor=actor,
            action=ActivityAction.PROMOTER_LOCATION_SAVED,
            entity_type=ENTITY_TYPE,
            entity_id=location.id,
            metadata={"created": created},
        )
        return location
