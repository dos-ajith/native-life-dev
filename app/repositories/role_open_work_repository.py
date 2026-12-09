from uuid import UUID

from sqlalchemy import exists, select
from sqlalchemy.orm import Session

from app.models.business import Business
from app.models.deal import Deal, DealStatus
from app.models.deal_invitation import DealInvitation, DealInvitationStatus
from app.models.delivery_request import DeliveryRequest, DeliveryRequestStatus
from app.models.order import DeliveryOption, Order, OrderStatus

OPEN_ROUTE_REQUEST_STATUSES = (
    DeliveryRequestStatus.REQUESTED,
    DeliveryRequestStatus.ACCEPTED,
    DeliveryRequestStatus.AWAITING_PAYMENT,
)
ACTIVE_ORDER_STATUSES = (
    OrderStatus.AWAITING_PAYMENT,
    OrderStatus.PENDING,
    OrderStatus.CONFIRMED,
    OrderStatus.SHIPPED,
)


class RoleOpenWorkRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def has_open_route_orders(self, promoter_id: UUID) -> bool:
        return bool(
            self._db.scalar(
                select(
                    exists().where(
                        DeliveryRequest.promoter_id == promoter_id,
                        DeliveryRequest.option == DeliveryOption.ROUTE,
                        DeliveryRequest.status.in_(OPEN_ROUTE_REQUEST_STATUSES),
                    )
                )
            )
        )

    def has_deal_in_review(self, promoter_id: UUID) -> bool:
        return bool(
            self._db.scalar(
                select(
                    exists().where(
                        Deal.status == DealStatus.IN_REVIEW,
                        Deal.id == DealInvitation.deal_id,
                        DealInvitation.user_id == promoter_id,
                        DealInvitation.status == DealInvitationStatus.ACCEPTED,
                    )
                )
            )
        )

    def has_active_business_orders(self, owner_id: UUID) -> bool:
        return bool(
            self._db.scalar(
                select(
                    exists().where(
                        Order.business_id == Business.id,
                        Business.owner_id == owner_id,
                        Order.status.in_(ACTIVE_ORDER_STATUSES),
                    )
                )
            )
        )
