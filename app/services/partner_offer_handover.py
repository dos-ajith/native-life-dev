from uuid import UUID

from sqlalchemy.orm import Session

from app.core.timezone import naive_app_now
from app.models.offer import OfferKind
from app.models.user import User
from app.repositories.offer_repository import OfferRepository
from app.services.instant_delivery_search import InstantDeliverySearch
from app.services.route_run_search import RouteRunSearch


class PartnerOfferHandover:
    def __init__(self, db: Session) -> None:
        self._offers = OfferRepository(db)
        self._searches: dict[OfferKind, InstantDeliverySearch | RouteRunSearch] = {
            OfferKind.INSTANT_DELIVERY: InstantDeliverySearch(db),
            OfferKind.ROUTE_RUN: RouteRunSearch(db),
        }

    def pass_on_all(self, partner_id: UUID, actor: User) -> None:
        for kind, search in self._searches.items():
            pending = self._offers.list_pending_for_candidate(kind, partner_id, naive_app_now())
            for subject_id in [offer.subject_id for offer in pending]:
                search.pass_on(subject_id, partner_id, actor)
