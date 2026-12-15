from collections.abc import Collection
from uuid import UUID

from sqlalchemy import ColumnElement, exists, select
from sqlalchemy.orm import InstrumentedAttribute, Session, joinedload

from app.models.delivery_partner_suspension import DeliveryPartnerSuspension


def is_suspended(user_id: InstrumentedAttribute[UUID]) -> ColumnElement[bool]:
    return exists().where(
        DeliveryPartnerSuspension.user_id == user_id,
        DeliveryPartnerSuspension.reactivated_at.is_(None),
    )


class DeliveryPartnerSuspensionRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def add(self, suspension: DeliveryPartnerSuspension) -> DeliveryPartnerSuspension:
        self._db.add(suspension)
        self._db.flush()
        return suspension

    def get_active(
        self, user_id: UUID, for_update: bool = False
    ) -> DeliveryPartnerSuspension | None:
        statement = (
            select(DeliveryPartnerSuspension)
            .where(
                DeliveryPartnerSuspension.user_id == user_id,
                DeliveryPartnerSuspension.reactivated_at.is_(None),
            )
            .execution_options(populate_existing=True)
        )
        if for_update:
            statement = statement.with_for_update()
        return self._db.scalar(statement)

    def active_by_user(
        self, user_ids: Collection[UUID]
    ) -> dict[UUID, DeliveryPartnerSuspension]:
        rows = self._db.scalars(
            select(DeliveryPartnerSuspension)
            .options(joinedload(DeliveryPartnerSuspension.suspended_by))
            .where(
                DeliveryPartnerSuspension.user_id.in_(user_ids),
                DeliveryPartnerSuspension.reactivated_at.is_(None),
            )
        )
        return {row.user_id: row for row in rows}

    def list_for_user(self, user_id: UUID) -> list[DeliveryPartnerSuspension]:
        return list(
            self._db.scalars(
                select(DeliveryPartnerSuspension)
                .options(
                    joinedload(DeliveryPartnerSuspension.suspended_by),
                    joinedload(DeliveryPartnerSuspension.reactivated_by),
                )
                .where(DeliveryPartnerSuspension.user_id == user_id)
                .order_by(
                    DeliveryPartnerSuspension.created_at.desc(), DeliveryPartnerSuspension.id
                )
            )
        )
