from uuid import UUID

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models.farm_verification import FarmVerification
from app.models.seller_verification import SellerVerification, SellerVerificationStatus
from app.models.user import User
from app.models.user_native_place import NativePlaceSlot, UserNativePlace
from app.schemas.pagination import PaginationParams


class VerificationReviewRepository[VerificationT: (SellerVerification, FarmVerification)]:
    def __init__(self, db: Session, model: type[VerificationT]) -> None:
        self._db = db
        self._model: type[VerificationT] = model

    def list_submitted(
        self, status: SellerVerificationStatus, params: PaginationParams, village_id: UUID | None
    ) -> tuple[list[VerificationT], int]:
        stmt = self._submitted(village_id).where(self._model.status == status)
        total = self._db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
        page = (
            stmt.options(joinedload(self._model.seller), selectinload(self._model.files))
            .order_by(self._model.submitted_at, self._model.id)
            .offset((params.page - 1) * params.page_size)
            .limit(params.page_size)
        )
        return list(self._db.scalars(page)), total

    def get_submitted(self, verification_id: UUID, village_id: UUID | None) -> VerificationT | None:
        return self._db.scalar(self._submitted(village_id).where(self._model.id == verification_id))

    def lock(self, verification: VerificationT) -> None:
        self._db.refresh(verification, with_for_update=True)

    def commit(self) -> None:
        self._db.commit()

    def _submitted(self, village_id: UUID | None) -> Select[VerificationT]:
        stmt = (
            select(self._model)
            .join(User, User.id == self._model.user_id)
            .where(self._model.submitted_at.is_not(None), User.deleted_at.is_(None))
        )
        if village_id is None:
            return stmt
        return stmt.where(
            self._model.user_id.in_(
                select(UserNativePlace.user_id).where(
                    UserNativePlace.village_id == village_id,
                    UserNativePlace.slot == NativePlaceSlot.PRIMARY,
                )
            )
        )
