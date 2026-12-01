from datetime import datetime
from typing import Self
from uuid import UUID

from app.models.delivery_attempt import DeliveryAttempt, DeliveryFailureReason
from app.schemas.base import BaseReadSchema


class DeliveryAttemptRead(BaseReadSchema):
    id: UUID
    attempt_number: int
    reason: DeliveryFailureReason
    note: str | None
    attempted_at: datetime
    photo_available: bool

    @classmethod
    def of(cls, attempt: DeliveryAttempt) -> Self:
        return cls(
            id=attempt.id,
            attempt_number=attempt.attempt_number,
            reason=attempt.reason,
            note=attempt.note,
            attempted_at=attempt.attempted_at,
            photo_available=attempt.proof_image_path is not None,
        )
