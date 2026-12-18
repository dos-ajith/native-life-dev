from datetime import datetime
from typing import TYPE_CHECKING, Annotated
from uuid import UUID

from pydantic import BaseModel, StringConstraints

from app.models.deal_hold import DEAL_HOLD_REASON_MAX_LENGTH
from app.schemas.post import PostAuthorRead

if TYPE_CHECKING:
    from app.models.deal_hold import DealHold

DEAL_HOLD_REASON_MIN_LENGTH = 3

HoldReason = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=DEAL_HOLD_REASON_MIN_LENGTH,
        max_length=DEAL_HOLD_REASON_MAX_LENGTH,
    ),
]


class DealHoldCreate(BaseModel):
    reason: HoldReason


class HeldDealRejection(BaseModel):
    reason: HoldReason


class DealHoldRead(BaseModel):
    id: UUID
    reason: str
    held_by: PostAuthorRead | None
    held_by_role: str
    held_at: datetime
    released_by: PostAuthorRead | None
    released_at: datetime | None

    @classmethod
    def from_hold(cls, hold: "DealHold") -> "DealHoldRead":
        return cls(
            id=hold.id,
            reason=hold.reason,
            held_by=PostAuthorRead.from_user(hold.holder) if hold.holder else None,
            held_by_role=hold.held_by_role,
            held_at=hold.created_at,
            released_by=PostAuthorRead.from_user(hold.releaser) if hold.releaser else None,
            released_at=hold.released_at,
        )
