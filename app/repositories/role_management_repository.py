from collections.abc import Collection
from uuid import UUID

from sqlalchemy import ColumnElement, and_, exists, func, or_, select
from sqlalchemy.orm import Session

from app.core.permissions import ADMIN_ROLE_SLUGS, VERIFIED_ACCOUNT_ROLE_SLUGS
from app.models.gis_village import GisVillage
from app.models.role import Role
from app.models.user import User
from app.models.user_has_role import user_has_roles
from app.models.user_native_place import NativePlaceSlot, UserNativePlace
from app.schemas.pagination import PaginationParams
from app.schemas.role_management import RoleManagementListQuery


def _holds_role(condition: ColumnElement[bool]) -> ColumnElement[bool]:
    return exists().where(
        user_has_roles.c.user_id == User.id,
        user_has_roles.c.role_id == Role.id,
        condition,
    )


def _pending_role() -> ColumnElement[bool]:
    return and_(
        Role.slug.in_(VERIFIED_ACCOUNT_ROLE_SLUGS),
        user_has_roles.c.verified_at.is_(None),
    )


class RoleManagementRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def search(
        self,
        query: RoleManagementListQuery,
        village_limit: UUID | None,
        limit_to_village: bool,
        params: PaginationParams,
    ) -> tuple[list[User], int]:
        conditions = self._conditions(query, village_limit, limit_to_village)
        total = self._db.scalar(select(func.count()).select_from(User).where(*conditions)) or 0
        offset = (params.page - 1) * params.page_size
        users = self._db.scalars(
            select(User)
            .where(*conditions)
            .order_by(User.created_at.desc(), User.id)
            .offset(offset)
            .limit(params.page_size)
        ).all()
        return list(users), total

    def primary_village_names(self, user_ids: Collection[UUID]) -> dict[UUID, tuple[UUID, str]]:
        if not user_ids:
            return {}
        rows = self._db.execute(
            select(UserNativePlace.user_id, GisVillage.id, GisVillage.name)
            .join(GisVillage, GisVillage.id == UserNativePlace.village_id)
            .where(
                UserNativePlace.user_id.in_(user_ids),
                UserNativePlace.slot == NativePlaceSlot.PRIMARY,
            )
        )
        return {user_id: (village_id, name) for user_id, village_id, name in rows}

    def _conditions(
        self,
        query: RoleManagementListQuery,
        village_limit: UUID | None,
        limit_to_village: bool,
    ) -> list[ColumnElement[bool]]:
        conditions: list[ColumnElement[bool]] = [
            User.deleted_at.is_(None),
            ~_holds_role(Role.slug.in_(ADMIN_ROLE_SLUGS)),
        ]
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
        if query.role is not None:
            conditions.append(_holds_role(and_(Role.slug == query.role, ~_pending_role())))
        if query.status is not None:
            conditions.append(User.status == query.status)
        if query.pending_verification is not None:
            pending = _holds_role(_pending_role())
            conditions.append(pending if query.pending_verification else ~pending)
        village_id = query.village_id
        if limit_to_village:
            if village_limit is None:
                conditions.append(User.id.is_(None))
            else:
                village_id = village_limit
        if village_id is not None:
            conditions.append(
                exists().where(
                    UserNativePlace.user_id == User.id,
                    UserNativePlace.slot == NativePlaceSlot.PRIMARY,
                    UserNativePlace.village_id == village_id,
                )
            )
        return conditions
