from decimal import Decimal
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.core.messages import DeliveryRequestMessages
from app.models.delivery_request import DeliveryRequest
from app.models.user import User
from app.repositories.delivery_request_repository import DeliveryRequestRepository
from app.repositories.order_repository import OrderRepository
from app.repositories.user_repository import UserRepository
from app.schemas.delivery_cash import (
    AdminCashHandoverCreate,
    CashHandoverRead,
    CashInHandPairRead,
)
from app.services.delivery_cash_handover_service import DeliveryCashHandoverService
from app.services.delivery_cash_service import courier_name
from app.services.delivery_partner_scope import DeliveryPartnerScope

ZERO = Decimal(0)

CashPair = tuple[UUID, UUID]


class AdminDeliveryCashService:
    def __init__(self, db: Session) -> None:
        self._requests = DeliveryRequestRepository(db)
        self._orders = OrderRepository(db)
        self._users = UserRepository(db)
        self._scope = DeliveryPartnerScope(db)
        self._handovers = DeliveryCashHandoverService(db)

    def list_owed(self, reviewer: User) -> list[CashInHandPairRead]:
        grouped: dict[CashPair, list[DeliveryRequest]] = {}
        for request in self._requests.list_cash_owed_to_promoters():
            if request.promoter_id is None or request.delivered_by_id is None:
                continue
            grouped.setdefault((request.promoter_id, request.delivered_by_id), []).append(request)
        covered: dict[UUID, bool] = {}
        reads = []
        for (promoter_id, courier_id), requests in grouped.items():
            if courier_id not in covered:
                covered[courier_id] = self._scope.covers(reviewer, courier_id)
            if covered[courier_id]:
                reads.append(self._pair(promoter_id, courier_id, requests))
        return reads

    def mark_received(self, payload: AdminCashHandoverCreate, reviewer: User) -> CashHandoverRead:
        if not self._scope.covers(reviewer, payload.courier_id):
            raise NotFoundError(DeliveryRequestMessages.NO_CASH_IN_HAND)
        return self._handovers.receive_for_promoter(payload, reviewer)

    def _pair(
        self, promoter_id: UUID, courier_id: UUID, requests: list[DeliveryRequest]
    ) -> CashInHandPairRead:
        order = self._orders.get(requests[0].order_id)
        if order is None:
            raise NotFoundError(DeliveryRequestMessages.NOT_FOUND)
        return CashInHandPairRead(
            promoter_id=promoter_id,
            promoter_name=courier_name(self._users.get_by_id_including_deleted(promoter_id)),
            courier_id=courier_id,
            courier_name=courier_name(self._users.get_by_id_including_deleted(courier_id)),
            total=sum((request.cash_collected_amount or ZERO for request in requests), ZERO),
            currency=order.currency,
            count=len(requests),
        )
