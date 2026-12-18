from collections.abc import Sequence
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.core.messages import VerificationReviewMessages
from app.models.farm_verification import FarmVerification, FarmVerificationFile
from app.models.seller_verification import SellerVerification, SellerVerificationDocument
from app.repositories.payout_repository import PayoutAccountRepository
from app.schemas.farm_verification import FarmVerificationFileRead
from app.schemas.seller_verification import SellerVerificationDocumentRead
from app.schemas.user import UserSummaryRead
from app.schemas.verification_review import (
    FarmVerificationReviewRead,
    SellerVerificationReviewRead,
)
from app.services.payout_account_service import account_read


def file_of(
    verification: SellerVerification | FarmVerification, file_id: UUID
) -> SellerVerificationDocument | FarmVerificationFile:
    file = next((item for item in verification.files if item.id == file_id), None)
    if file is None:
        raise NotFoundError(VerificationReviewMessages.FILE_NOT_FOUND)
    return file


def seller_reviews(
    db: Session, verifications: Sequence[SellerVerification]
) -> list[SellerVerificationReviewRead]:
    accounts = {
        account.user_id: account_read(account)
        for account in PayoutAccountRepository(db).personal_for_users(
            [verification.user_id for verification in verifications]
        )
    }
    return [
        SellerVerificationReviewRead(
            id=verification.id,
            seller=UserSummaryRead.model_validate(verification.seller),
            status=verification.status,
            business_name=verification.business_name,
            address_line=verification.address_line,
            latitude=verification.latitude,
            longitude=verification.longitude,
            documents=[
                SellerVerificationDocumentRead.model_validate(item) for item in verification.files
            ],
            payout_account=accounts.get(verification.user_id),
            review_note=verification.review_note,
            submitted_at=verification.submitted_at,
        )
        for verification in verifications
    ]


def farm_review(verification: FarmVerification) -> FarmVerificationReviewRead:
    return FarmVerificationReviewRead(
        id=verification.id,
        seller=UserSummaryRead.model_validate(verification.seller),
        status=verification.status,
        latitude=verification.latitude,
        longitude=verification.longitude,
        documents=[FarmVerificationFileRead.model_validate(item) for item in verification.files],
        review_note=verification.review_note,
        submitted_at=verification.submitted_at,
    )
