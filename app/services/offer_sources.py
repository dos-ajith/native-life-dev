from collections.abc import Sequence
from datetime import timedelta
from typing import Protocol
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.offer import Offer, OfferKind
from app.services.deal_participation_search import DealParticipationSearch
from app.services.deal_publication_search import DealPublicationSearch
from app.services.instant_delivery_search import InstantDeliverySearch
from app.services.offer_service import OfferCandidate
from app.services.route_run_search import RouteRunSearch


class OfferSource(Protocol):
    def ranked_candidates(self, subject_id: UUID) -> Sequence[OfferCandidate]: ...

    def window(self) -> timedelta: ...

    def offered(self, offer: Offer) -> None: ...

    def exhausted(self, subject_id: UUID) -> None: ...


def offer_sources(db: Session) -> dict[OfferKind, OfferSource]:
    return {
        OfferKind.DEAL_PUBLICATION: DealPublicationSearch(db),
        OfferKind.INSTANT_DELIVERY: InstantDeliverySearch(db),
        OfferKind.ROUTE_RUN: RouteRunSearch(db),
        OfferKind.DEAL_PARTICIPATION: DealParticipationSearch(db),
    }
