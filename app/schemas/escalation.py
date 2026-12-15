import enum
from datetime import datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.escalation import EscalationResolution
from app.models.offer import OfferKind, OfferStatus
from app.schemas.validators import NonBlankStr

CLOSE_NOTE_LENGTH = 1000


class EscalationStatus(enum.StrEnum):
    OPEN = "open"
    RESOLVED = "resolved"


class EscalationReason(enum.StrEnum):
    NO_PROMOTER = "no_promoter"
    NO_BUSINESS = "no_business"
    NO_DELIVERY_PARTNER = "no_delivery_partner"
    PARTNER_CANCELLED = "partner_cancelled"


class EscalationStage(enum.StrEnum):
    WAITING = "waiting"
    SEARCHING = "searching"
    ENDED = "ended"


class EscalationSubjectType(enum.StrEnum):
    DEAL = "deal"
    ORDER = "order"
    DELIVERY_ROUTE = "delivery_route"


class EscalationListQuery(BaseModel):
    status: EscalationStatus = EscalationStatus.OPEN
    kind: OfferKind | None = None
    village_id: UUID | None = None


class EscalationSubjectRead(BaseModel):
    type: EscalationSubjectType
    id: UUID | None
    name: str | None


class EscalationVillageRead(BaseModel):
    id: UUID
    name: str


class EscalationResolverRead(BaseModel):
    id: UUID
    name: str


class EscalationRead(BaseModel):
    id: UUID
    kind: OfferKind
    reason: EscalationReason
    status: EscalationStatus
    stage: EscalationStage | None
    subject: EscalationSubjectRead
    village: EscalationVillageRead
    raised_at: datetime
    resolution: EscalationResolution | None
    resolved_at: datetime | None
    resolved_by: EscalationResolverRead | None
    resolution_note: str | None


class EscalationCandidateRead(BaseModel):
    id: UUID
    name: str
    owner_name: str | None
    distance_km: Decimal
    average_rating: float | None
    last_answer: OfferStatus | None


class EscalationPick(BaseModel):
    candidate_id: UUID


class EscalationClose(BaseModel):
    note: Annotated[NonBlankStr, Field(max_length=CLOSE_NOTE_LENGTH)]
