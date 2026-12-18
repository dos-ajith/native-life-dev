from sqlalchemy.orm import Session

from app.models.user import User
from app.schemas.verification_submission import VerificationSubmission, VerificationSubmissionRead
from app.services.farm_verification_service import FarmVerificationService
from app.services.seller_verification_service import SellerVerificationService
from app.services.verification_files import VerificationFileBatch


class VerificationSubmissionService:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._seller = SellerVerificationService(db)
        self._farm = FarmVerificationService(db)

    def submit(
        self, submission: VerificationSubmission, actor: User, private_upload_dir: str
    ) -> VerificationSubmissionRead:
        batch = VerificationFileBatch(private_upload_dir)
        try:
            seller, seller_resubmitted = self._seller.stage_submission(
                submission.details, submission.documents, actor, batch
            )
            farm, farm_resubmitted = (
                self._farm.stage_submission(submission.farm, actor, batch)
                if submission.farm is not None
                else (None, False)
            )
            self._db.commit()
        except Exception:
            self._db.rollback()
            batch.discard_saved()
            raise
        batch.discard_replaced()
        self._seller.announce_submission(seller, actor, seller_resubmitted)
        if farm is not None:
            self._farm.announce_submission(farm, actor, farm_resubmitted)
        return VerificationSubmissionRead(
            seller=self._seller.get_mine(actor), farm=self._farm.get_mine(actor)
        )
