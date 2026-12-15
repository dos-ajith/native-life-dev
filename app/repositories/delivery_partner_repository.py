from datetime import datetime
from uuid import UUID

from sqlalchemy import ColumnElement, exists, func, or_, select
from sqlalchemy.orm import Session

from app.core.permissions import RoleSlug
from app.models.role import Role
from app.models.user import User
from app.models.user_has_role import UserRoleAssignment
from app.models.user_native_place import NativePlaceSlot, UserNativePlace
from app.repositories.delivery_partner_suspension_repository import is_suspended
from app.repositories.partner_availability_repository import has_online_partner
from app.schemas.delivery_partner import DeliveryPartnerListQuery
from app.schemas.pagination import PaginationParams


def is_delivery_partner() -> ColumnElement[bool]:
    return exists().where(
        UserRoleAssignment.user_id == User.id,
        UserRoleAssignment.role_id == Role.id,
        UserRoleAssignment.verified_at.is_not(None),
        Role.slug == RoleSlug.DELIVERY_PARTNER,
    )


def _from_village(village_id: UUID) -> ColumnElement[bool]:
    return exists().where(
        UserNativePlace.user_id == User.id,
        UserNativePlace.slot == NativePlaceSlot.PRIMARY,
        UserNativePlace.village_id == village_id,
    )


class DeliveryPartnerRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def get(self, user_id: UUID) -> User | None:
        return self._db.scalar(
            select(User).where(User.id == user_id, User.deleted_at.is_(None), is_delivery_partner())
        )

    def search(
        self,
        query: DeliveryPartnerListQuery,
        village_id: UUID | None,
        stale_before: datetime,
        params: PaginationParams,
    ) -> tuple[list[User], int]:
        conditions = [User.deleted_at.is_(None), is_delivery_partner()]
        if village_id is not None:
            conditions.append(_from_village(village_id))
        if query.suspended is not None:
            suspended = is_suspended(User.id)
            conditions.append(suspended if query.suspended else ~suspended)
        if query.online is not None:
            online = has_online_partner(User.id, stale_before)
            conditions.append(online if query.online else ~online)
        if query.search is not None:
            conditions.append(
                or_(
                    func.concat(User.first_name, " ", User.last_name).icontains(
                        query.search, autoescape=True
                    ),
                    User.email.icontains(query.search, autoescape=True),
                    User.phone.icontains(query.search, autoescape=True),
                )
            )
        total = self._db.scalar(select(func.count()).select_from(User).where(*conditions)) or 0
        users = self._db.scalars(
            select(User)
            .where(*conditions)
            .order_by(User.first_name, User.last_name, User.id)
            .offset((params.page - 1) * params.page_size)
            .limit(params.page_size)
        )
        return list(users), total
