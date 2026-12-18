from uuid import UUID

from app.models.offer import OfferKind
from app.repositories.offer_repository import OfferRepository


def awaits_business(
    offers: OfferRepository,
    deal_id: UUID,
    business_id: UUID | None,
    participating_business_id: UUID | None,
) -> bool:
    return (
        business_id is None
        and participating_business_id is None
        and offers.exists_for_subject(OfferKind.DEAL_PARTICIPATION, deal_id)
    )
