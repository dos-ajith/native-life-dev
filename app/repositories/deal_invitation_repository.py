from collections.abc import Sequence
from datetime import datetime
from uuid import UUID

from sqlalchemy import Select, and_, delete, exists, select, update
from sqlalchemy.orm import QueryableAttribute, Session

from app.core.permissions import RoleSlug
from app.models.deal import Deal, DealStatus
from app.models.deal_invitation import DealInvitation, DealInvitationStatus
from app.models.deal_native import DealNative
from app.models.role import Role
from app.models.user import User, UserStatus
from app.models.user_has_role import UserRoleAssignment
from app.models.user_native_place import NativePlaceSlot, UserNativePlace


def _eligible_promoters(
    deal_id: UUID | QueryableAttribute[UUID],
    creator_id: UUID | QueryableAttribute[UUID],
) -> Select[UUID]:
    return (
        select(User.id)
        .join(UserRoleAssignment, UserRoleAssignment.user_id == User.id)
        .join(Role, Role.id == UserRoleAssignment.role_id)
        .join(
            UserNativePlace,
            and_(
                UserNativePlace.user_id == User.id,
                UserNativePlace.slot == NativePlaceSlot.PRIMARY,
            ),
        )
        .join(DealNative, DealNative.village_id == UserNativePlace.village_id)
        .where(
            DealNative.deal_id == deal_id,
            Role.slug == RoleSlug.PROMOTER,
            UserRoleAssignment.verified_at.is_not(None),
            User.deleted_at.is_(None),
            User.status == UserStatus.ACTIVE,
            User.id != creator_id,
        )
    )


class DealInvitationRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def add_accepted(self, deal_id: UUID, user_id: UUID, role_id: UUID, now: datetime) -> None:
        self._db.add(
            DealInvitation(
                deal_id=deal_id,
                user_id=user_id,
                role_id=role_id,
                status=DealInvitationStatus.ACCEPTED,
                decided_at=now,
            )
        )
        self._db.flush()

    def is_eligible(self, deal_id: UUID, creator_id: UUID, user_id: UUID) -> bool:
        candidates = _eligible_promoters(deal_id, creator_id).where(User.id == user_id)
        return bool(self._db.scalar(select(exists(candidates))))

    def get_for_user(self, deal_id: UUID, user_id: UUID) -> DealInvitation | None:
        return self._db.scalar(
            select(DealInvitation).where(
                DealInvitation.deal_id == deal_id, DealInvitation.user_id == user_id
            )
        )

    def accepted_user_id(self, deal_id: UUID) -> UUID | None:
        return self._db.scalar(
            select(DealInvitation.user_id).where(
                DealInvitation.deal_id == deal_id,
                DealInvitation.status == DealInvitationStatus.ACCEPTED,
            )
        )

    def accepted_user_ids(self, deal_id: UUID) -> list[UUID]:
        return list(
            self._db.scalars(
                select(DealInvitation.user_id).where(
                    DealInvitation.deal_id == deal_id,
                    DealInvitation.status == DealInvitationStatus.ACCEPTED,
                )
            )
        )

    def list_open_for_user(self, user_id: UUID, now: datetime) -> list[DealInvitation]:
        conditions = [
            DealInvitation.user_id == user_id,
            DealInvitation.status == DealInvitationStatus.INVITED,
            Deal.status == DealStatus.PENDING_ACCEPTANCE,
            Deal.deleted_at.is_(None),
            Deal.acceptance_deadline > now,
            exists(_eligible_promoters(Deal.id, Deal.created_by).where(User.id == user_id)),
        ]
        invitations = self._db.scalars(
            select(DealInvitation)
            .join(Deal, Deal.id == DealInvitation.deal_id)
            .where(*conditions)
            .order_by(DealInvitation.created_at.desc(), DealInvitation.id)
        ).all()
        return list(invitations)

    def accept(self, deal_id: UUID, user_id: UUID, now: datetime) -> bool:
        return self._decide(deal_id, user_id, DealInvitationStatus.ACCEPTED, now)

    def decline(self, deal_id: UUID, user_id: UUID, now: datetime) -> bool:
        return self._decide(deal_id, user_id, DealInvitationStatus.DECLINED, now)

    def delete_for_deal(self, deal_id: UUID) -> None:
        self._db.execute(
            delete(DealInvitation)
            .where(DealInvitation.deal_id == deal_id)
            .execution_options(synchronize_session=False)
        )

    def close_open(self, deal_ids: Sequence[UUID]) -> None:
        if not deal_ids:
            return
        self._db.execute(
            update(DealInvitation)
            .where(
                DealInvitation.deal_id.in_(deal_ids),
                DealInvitation.status == DealInvitationStatus.INVITED,
            )
            .values(status=DealInvitationStatus.CLOSED)
            .execution_options(synchronize_session=False)
        )

    def _decide(
        self, deal_id: UUID, user_id: UUID, status: DealInvitationStatus, now: datetime
    ) -> bool:
        result = self._db.execute(
            update(DealInvitation)
            .where(
                DealInvitation.deal_id == deal_id,
                DealInvitation.user_id == user_id,
                DealInvitation.status == DealInvitationStatus.INVITED,
            )
            .values(status=status, decided_at=now)
            .returning(DealInvitation.id)
            .execution_options(synchronize_session=False)
        )
        return result.first() is not None
