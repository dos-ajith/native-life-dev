from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.delivery_attempt import DeliveryAttempt
from app.models.delivery_request import DeliveryRequest


class DeliveryAttemptRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def add(self, attempt: DeliveryAttempt) -> DeliveryAttempt:
        self._db.add(attempt)
        self._db.flush()
        return attempt

    def get(self, attempt_id: UUID) -> DeliveryAttempt | None:
        return self._db.get(DeliveryAttempt, attempt_id)

    def latest_for_order(self, order_id: UUID) -> DeliveryAttempt | None:
        return self._db.scalar(
            select(DeliveryAttempt)
            .join(DeliveryRequest, DeliveryRequest.id == DeliveryAttempt.delivery_request_id)
            .where(DeliveryRequest.order_id == order_id)
            .order_by(DeliveryAttempt.attempted_at.desc(), DeliveryAttempt.attempt_number.desc())
            .limit(1)
        )

    def list_for_request(self, request_id: UUID) -> list[DeliveryAttempt]:
        stmt = (
            select(DeliveryAttempt)
            .where(DeliveryAttempt.delivery_request_id == request_id)
            .order_by(DeliveryAttempt.attempt_number)
        )
        return list(self._db.scalars(stmt))
