from datetime import datetime
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.deal_hold import DealHold


class DealHoldRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def add(self, hold: DealHold) -> DealHold:
        self._db.add(hold)
        self._db.flush()
        return hold

    def get_active(self, deal_id: UUID) -> DealHold | None:
        return self._db.scalar(
            select(DealHold).where(DealHold.deal_id == deal_id, DealHold.released_at.is_(None))
        )

    def list_for_deal(self, deal_id: UUID) -> list[DealHold]:
        return list(
            self._db.scalars(
                select(DealHold)
                .where(DealHold.deal_id == deal_id)
                .order_by(DealHold.created_at.desc(), DealHold.id)
            ).unique()
        )

    def release(self, hold_id: UUID, released_by: UUID, now: datetime) -> bool:
        result = self._db.execute(
            update(DealHold)
            .where(DealHold.id == hold_id, DealHold.released_at.is_(None))
            .values(released_by=released_by, released_at=now)
            .returning(DealHold.id)
            .execution_options(synchronize_session=False)
        )
        return result.first() is not None
