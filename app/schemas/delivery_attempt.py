from datetime import datetime

from app.models.delivery_attempt import DeliveryFailureReason
from app.schemas.base import BaseReadSchema


class DeliveryAttemptRead(BaseReadSchema):
    attempt_number: int
    reason: DeliveryFailureReason
    note: str | None
    attempted_at: datetime
