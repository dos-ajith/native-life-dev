from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.seller_verification import SellerVerification


class SellerVerificationRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def get_by_user(self, user_id: UUID) -> SellerVerification | None:
        return self._db.scalar(
            select(SellerVerification).where(SellerVerification.user_id == user_id)
        )

    def get_by_user_for_update(self, user_id: UUID) -> SellerVerification | None:
        return self._db.scalar(
            select(SellerVerification)
            .where(SellerVerification.user_id == user_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )

    def add(self, verification: SellerVerification) -> SellerVerification:
        self._db.add(verification)
        self._db.flush()
        return verification

    def refresh(self, verification: SellerVerification) -> None:
        self._db.refresh(verification)

    def commit(self) -> None:
        self._db.commit()
