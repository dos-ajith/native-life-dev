from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import BusinessRuleError
from app.models.user import User
from app.repositories.partner_availability_repository import PartnerAvailabilityRepository
from app.services.partner_offer_handover import PartnerOfferHandover


class DeliveryPartnerExit:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._availability = PartnerAvailabilityRepository(db)
        self._handover = PartnerOfferHandover(db)

    def stage(self, partner_id: UUID, active_job_message: str) -> None:
        self._availability.lock_offering()
        if self._availability.is_on_a_job(partner_id):
            self._db.rollback()
            raise BusinessRuleError(active_job_message)
        self._availability.take_offline(partner_id)

    def finish(self, partner_id: UUID, actor: User) -> None:
        self._handover.pass_on_all(partner_id, actor)
