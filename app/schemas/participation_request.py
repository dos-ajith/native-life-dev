from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from app.schemas.base import BaseReadSchema
from app.schemas.deal import DealBusinessRead, DealRead

if TYPE_CHECKING:
    from app.models.business import Business
    from app.models.deal import Deal
    from app.models.offer import Offer
    from app.models.user import User


class ParticipationRequestRead(BaseReadSchema):
    id: UUID
    business: DealBusinessRead
    offered_at: datetime
    expires_at: datetime
    deal: DealRead

    @classmethod
    def from_offer(
        cls, offer: "Offer", business: "Business", deal: "Deal", viewer: "User"
    ) -> "ParticipationRequestRead":
        return cls(
            id=offer.id,
            business=DealBusinessRead(id=business.id, name=business.name),
            offered_at=offer.offered_at,
            expires_at=offer.expires_at,
            deal=DealRead.from_deal(deal, viewer),
        )
