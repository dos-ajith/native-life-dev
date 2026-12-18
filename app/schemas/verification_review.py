from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.seller_verification import SellerVerificationStatus
from app.schemas.base import BaseReadSchema
from app.schemas.farm_verification import FarmVerificationFileRead
from app.schemas.payout import PayoutAccountRead
from app.schemas.seller_verification import SellerVerificationDocumentRead
from app.schemas.user import UserSummaryRead
from app.schemas.validators import NonBlankStr

REVIEW_NOTE_LENGTH = 1000


class VerificationChangeRequest(BaseModel):
    review_note: Annotated[NonBlankStr, Field(max_length=REVIEW_NOTE_LENGTH)]


class SellerVerificationReviewRead(BaseReadSchema):
    id: UUID
    seller: UserSummaryRead
    status: SellerVerificationStatus
    business_name: str | None
    address_line: str | None
    latitude: float | None
    longitude: float | None
    documents: list[SellerVerificationDocumentRead]
    payout_account: PayoutAccountRead | None
    review_note: str | None
    submitted_at: datetime | None


class FarmVerificationReviewRead(BaseReadSchema):
    id: UUID
    seller: UserSummaryRead
    status: SellerVerificationStatus
    latitude: float | None
    longitude: float | None
    documents: list[FarmVerificationFileRead]
    review_note: str | None
    submitted_at: datetime | None
