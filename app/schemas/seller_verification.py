import enum
from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.seller_verification import (
    ADDRESS_LINE_LENGTH,
    BUSINESS_NAME_LENGTH,
    SellerVerificationStatus,
)
from app.schemas.base import BaseReadSchema
from app.schemas.payout import PayoutAccountRead
from app.schemas.post import Latitude, Longitude
from app.schemas.validators import AlphanumericStr, NonBlankStr
from app.schemas.verification_document import VerificationDocumentRead


class SellerVerificationItem(enum.StrEnum):
    DETAILS = "details"
    DOCUMENT = "document"
    PAYOUT_ACCOUNT = "payout_account"


class SellerVerificationWrite(BaseModel):
    business_name: Annotated[AlphanumericStr, Field(max_length=BUSINESS_NAME_LENGTH)]
    address_line: Annotated[NonBlankStr, Field(max_length=ADDRESS_LINE_LENGTH)]
    latitude: Latitude
    longitude: Longitude


class SellerVerificationDocumentRead(BaseReadSchema):
    id: UUID
    document_key: str | None
    file_name: str
    content_type: str
    file_size_bytes: int
    created_at: datetime


class SellerVerificationRead(BaseReadSchema):
    is_required: bool
    status: SellerVerificationStatus
    business_name: str | None
    address_line: str | None
    latitude: float | None
    longitude: float | None
    required_documents: list[VerificationDocumentRead]
    documents: list[SellerVerificationDocumentRead]
    payout_account: PayoutAccountRead | None
    missing: list[SellerVerificationItem]
    missing_documents: list[str]
    review_note: str | None
    submitted_at: datetime | None
