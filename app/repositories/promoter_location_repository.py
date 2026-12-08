from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.promoter_location import PromoterLocation


class PromoterLocationRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def get_by_user(self, user_id: UUID) -> PromoterLocation | None:
        return self._db.scalar(select(PromoterLocation).where(PromoterLocation.user_id == user_id))

    def add(self, location: PromoterLocation) -> PromoterLocation:
        self._db.add(location)
        self._db.flush()
        return location

    def refresh(self, location: PromoterLocation) -> None:
        self._db.refresh(location)

    def commit(self) -> None:
        self._db.commit()
