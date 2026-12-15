import hashlib
import hmac
from uuid import UUID

from app.core.config import get_settings
from app.models.order import Order

COLLECTION_OTP_LENGTH = 6
COLLECTION_OTP_MAX_ATTEMPTS = 5
COLLECTION_OTP_PURPOSE = "order-collection"


def collection_otp(order_id: UUID, version: int) -> str:
    key = get_settings().jwt_secret_key.encode()
    message = f"{COLLECTION_OTP_PURPOSE}:{order_id}:{version}".encode()
    digest = hmac.new(key, message, hashlib.sha256).digest()
    number = int.from_bytes(digest[:8], "big") % 10**COLLECTION_OTP_LENGTH
    return f"{number:0{COLLECTION_OTP_LENGTH}d}"


def collection_otp_matches(order: Order, supplied: str) -> bool:
    expected = collection_otp(order.id, order.collection_otp_version)
    return hmac.compare_digest(expected.encode(), supplied.encode())


def collection_otp_for(order: Order, reader_id: UUID) -> str | None:
    if not order.is_collectable or order.handover_recipient_id != reader_id:
        return None
    return collection_otp(order.id, order.collection_otp_version)


def collection_attempts_left(order: Order) -> int | None:
    if not order.is_collectable:
        return None
    return max(COLLECTION_OTP_MAX_ATTEMPTS - order.collection_otp_attempts, 0)
