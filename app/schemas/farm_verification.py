import enum
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from app.models.seller_verification import SellerVerificationStatus
from app.schemas.base import BaseReadSchema
from app.schemas.post import Latitude, Longitude
from app.schemas.verification_document import VerificationDocumentRead


class FarmVerificationItem(enum.StrEnum):
    LOCATION = "location"
    DOCUMENT = "document"


class FarmVerificationWrite(BaseModel):
    latitude: Latitude
    longitude: Longitude


class FarmVerificationFileRead(BaseReadSchema):
    id: UUID
    document_key: str | None
    file_name: str
    content_type: str
    file_size_bytes: int
    created_at: datetime


class FarmVerificationRead(BaseReadSchema):
    status: SellerVerificationStatus
    latitude: float | None
    longitude: float | None
    required_documents: list[VerificationDocumentRead]
    documents: list[FarmVerificationFileRead]
    missing: list[FarmVerificationItem]
    missing_documents: list[str]
    review_note: str | None
    submitted_at: datetime | None
