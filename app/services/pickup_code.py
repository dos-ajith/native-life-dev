import hashlib
import hmac
from uuid import UUID

from app.core.config import get_settings
from app.models.delivery_request import DeliveryRequest, DeliveryRequestStatus
from app.models.order import DeliveryOption

PICKUP_CODE_LENGTH = 6
PICKUP_CODE_MAX_ATTEMPTS = 5
PICKUP_CODE_PURPOSE = "delivery-pickup"


def pickup_code(request_id: UUID, version: int) -> str:
    key = get_settings().jwt_secret_key.encode()
    message = f"{PICKUP_CODE_PURPOSE}:{request_id}:{version}".encode()
    digest = hmac.new(key, message, hashlib.sha256).digest()
    number = int.from_bytes(digest[:8], "big") % 10**PICKUP_CODE_LENGTH
    return f"{number:0{PICKUP_CODE_LENGTH}d}"


def pickup_code_matches(request: DeliveryRequest, supplied: str) -> bool:
    expected = pickup_code(request.id, request.pickup_code_version)
    return hmac.compare_digest(expected.encode(), supplied.encode())


def pickup_code_is_visible(request: DeliveryRequest) -> bool:
    return (
        request.is_partner_matched
        and request.status == DeliveryRequestStatus.ACCEPTED
        and request.picked_up_at is None
    )


def parcel_is_awaiting_return(request: DeliveryRequest) -> bool:
    return (
        request.option == DeliveryOption.INSTANT
        and request.status == DeliveryRequestStatus.FAILED
        and request.picked_up_at is not None
        and request.returned_at is None
    )
