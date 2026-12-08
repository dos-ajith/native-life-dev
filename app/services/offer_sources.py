from collections.abc import Sequence
from datetime import timedelta
from typing import Protocol
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.offer import Offer, OfferKind


class OfferSource(Protocol):
    def ranked_candidate_ids(self, subject_id: UUID) -> Sequence[UUID]: ...

    def window(self) -> timedelta: ...

    def offered(self, offer: Offer) -> None: ...

    def exhausted(self, subject_id: UUID) -> None: ...


def offer_sources(db: Session) -> dict[OfferKind, OfferSource]:
    return {}
