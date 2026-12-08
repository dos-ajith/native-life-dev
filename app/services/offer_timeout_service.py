import logging
from collections.abc import Mapping
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError
from app.core.timezone import naive_app_now
from app.models.offer import OfferKind
from app.repositories.offer_repository import OfferRepository
from app.services.offer_service import OfferService
from app.services.offer_sources import OfferSource

logger = logging.getLogger("app.offers")


class OfferTimeoutService:
    def __init__(self, db: Session, sources: Mapping[OfferKind, OfferSource]) -> None:
        self._db = db
        self._offers = OfferRepository(db)
        self._service = OfferService(db)
        self._sources = sources

    def process_overdue(self) -> int:
        overdue = [
            (offer.id, offer.kind, offer.subject_id)
            for offer in self._offers.list_overdue(self._sources.keys(), naive_app_now())
        ]
        return sum(self._advance(*offer) for offer in overdue)

    def _advance(self, offer_id: UUID, kind: OfferKind, subject_id: UUID) -> bool:
        source = self._sources[kind]
        try:
            following = self._service.expire(
                offer_id, source.ranked_candidate_ids(subject_id), source.window()
            )
            if following is None:
                source.exhausted(subject_id)
            else:
                source.offered(following)
        except ConflictError:
            return False
        except Exception:
            self._db.rollback()
            logger.exception("Could not advance overdue offer %s", offer_id)
            return False
        return True
