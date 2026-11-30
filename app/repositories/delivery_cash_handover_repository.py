from sqlalchemy import ColumnElement, and_, func, select
from sqlalchemy.orm import Session

from app.models.delivery_cash_handover import DeliveryCashHandover
from app.schemas.pagination import PaginationParams


class DeliveryCashHandoverRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def add(self, handover: DeliveryCashHandover) -> DeliveryCashHandover:
        self._db.add(handover)
        self._db.flush()
        return handover

    def page(
        self, filters: list[ColumnElement[bool]], params: PaginationParams
    ) -> tuple[list[DeliveryCashHandover], int]:
        condition = and_(*filters)
        total = (
            self._db.scalar(select(func.count()).select_from(DeliveryCashHandover).where(condition))
            or 0
        )
        rows = self._db.scalars(
            select(DeliveryCashHandover)
            .where(condition)
            .order_by(DeliveryCashHandover.received_at.desc(), DeliveryCashHandover.id)
            .offset((params.page - 1) * params.page_size)
            .limit(params.page_size)
        ).all()
        return list(rows), total
