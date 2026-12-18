from collections.abc import Mapping
from dataclasses import dataclass, field

from fastapi import UploadFile

from app.schemas.base import BaseReadSchema
from app.schemas.farm_verification import FarmVerificationRead, FarmVerificationWrite
from app.schemas.seller_verification import SellerVerificationRead, SellerVerificationWrite


@dataclass(frozen=True)
class FarmSubmission:
    location: FarmVerificationWrite | None = None
    documents: Mapping[str, list[UploadFile]] = field(default_factory=dict)


@dataclass(frozen=True)
class VerificationSubmission:
    details: SellerVerificationWrite
    documents: Mapping[str, list[UploadFile]]
    farm: FarmSubmission | None


class VerificationSubmissionRead(BaseReadSchema):
    seller: SellerVerificationRead
    farm: FarmVerificationRead
