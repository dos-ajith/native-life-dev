from pathlib import Path
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.core.messages import DeliveryRequestMessages, OrderMessages
from app.models.delivery_request import DeliveryRequest
from app.models.order import Order
from app.models.user import User
from app.repositories.delivery_attempt_repository import DeliveryAttemptRepository
from app.repositories.delivery_request_repository import DeliveryRequestRepository
from app.repositories.order_repository import OrderRepository


class DeliveryProofService:
    def __init__(self, db: Session) -> None:
        self._requests = DeliveryRequestRepository(db)
        self._orders = OrderRepository(db)
        self._attempts = DeliveryAttemptRepository(db)

    def path_for_customer(self, order_id: UUID, actor: User) -> str:
        order = self._customer_order(order_id, actor)
        return self._proof_path(self._requests.latest_for_order(order.id))

    def path_for_courier(self, request_id: UUID, actor: User) -> str:
        return self._proof_path(self._requests.get_for_courier(request_id, actor.id))

    def path_for_promoter(self, request_id: UUID, actor: User) -> str:
        return self._proof_path(self._promoter_request(request_id, actor))

    def attempt_photo_for_courier(self, request_id: UUID, attempt_id: UUID, actor: User) -> str:
        return self._attempt_photo(self._requests.get_for_courier(request_id, actor.id), attempt_id)

    def attempt_photo_for_promoter(self, request_id: UUID, attempt_id: UUID, actor: User) -> str:
        return self._attempt_photo(self._promoter_request(request_id, actor), attempt_id)

    def attempt_photo_for_customer(self, order_id: UUID, attempt_id: UUID, actor: User) -> str:
        order = self._customer_order(order_id, actor)
        attempt = self._attempts.get(attempt_id)
        request = self._requests.get(attempt.delivery_request_id) if attempt is not None else None
        if request is not None and request.order_id != order.id:
            request = None
        return self._attempt_photo(request, attempt_id)

    def _customer_order(self, order_id: UUID, actor: User) -> Order:
        order = self._orders.get(order_id)
        if order is None or order.customer_id != actor.id:
            raise NotFoundError(OrderMessages.NOT_FOUND)
        return order

    def _promoter_request(self, request_id: UUID, actor: User) -> DeliveryRequest | None:
        request = self._requests.get(request_id)
        if request is not None and request.promoter_id != actor.id:
            return None
        return request

    def _proof_path(self, request: DeliveryRequest | None) -> str:
        path = request.proof_image_path if request is not None else None
        return _existing_file(path, DeliveryRequestMessages.PROOF_NOT_FOUND)

    def _attempt_photo(self, request: DeliveryRequest | None, attempt_id: UUID) -> str:
        attempt = self._attempts.get(attempt_id)
        if request is None or attempt is None or attempt.delivery_request_id != request.id:
            raise NotFoundError(DeliveryRequestMessages.ATTEMPT_PHOTO_NOT_FOUND)
        return _existing_file(
            attempt.proof_image_path, DeliveryRequestMessages.ATTEMPT_PHOTO_NOT_FOUND
        )


def _existing_file(path: str | None, missing_message: str) -> str:
    if path is None or not Path(path).is_file():
        raise NotFoundError(missing_message)
    return path
