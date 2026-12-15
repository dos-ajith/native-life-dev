from datetime import date, datetime, time
from decimal import Decimal
from typing import TYPE_CHECKING, Annotated, Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.order import DeliveryOption, OrderStatus, OrderType, PaymentMethod
from app.schemas.base import BaseReadSchema
from app.schemas.payment import OrderPaymentRead
from app.schemas.validators import NonBlankStr
from app.services.collection_otp import COLLECTION_OTP_LENGTH, collection_attempts_left
from app.services.pickup_code import PICKUP_CODE_LENGTH

if TYPE_CHECKING:
    from app.models.deal import Deal
    from app.models.order import Order, OrderItem
    from app.models.user import User

CancellationReason = Annotated[NonBlankStr, Field(max_length=500)]
ORDER_SEARCH_MAX_LENGTH = 100
OrderSearch = Annotated[NonBlankStr, Field(max_length=ORDER_SEARCH_MAX_LENGTH)]


class OrderStatusUpdate(BaseModel):
    status: OrderStatus


class PickupCodeConfirm(BaseModel):
    code: str = Field(pattern=rf"^[0-9]{{{PICKUP_CODE_LENGTH}}}$")


class CollectionOtpConfirm(BaseModel):
    code: str = Field(pattern=rf"^[0-9]{{{COLLECTION_OTP_LENGTH}}}$")


class OrderCancel(BaseModel):
    reason: CancellationReason | None = None


class OrderListQuery(BaseModel):
    model_config = ConfigDict(frozen=True)

    status: OrderStatus | None = None


class SellerOrderFilter(BaseModel):
    model_config = ConfigDict(frozen=True)

    deal_id: UUID | None = None
    search: OrderSearch | None = Field(
        default=None, description="Search order numbers and customer names."
    )


class SellerOrderListQuery(SellerOrderFilter):
    status: OrderStatus | None = None


class OrderStatusCountsRead(BaseModel):
    total: int
    by_status: dict[OrderStatus, int]


class OrderItemRead(BaseModel):
    id: UUID
    deal_item_id: UUID | None
    product_id: UUID | None
    product_name: str
    unit_price: Decimal
    quantity: int
    line_total: Decimal
    tax_percent: Decimal
    tax_amount: Decimal

    @classmethod
    def from_item(cls, item: "OrderItem") -> "OrderItemRead":
        return cls(
            id=item.id,
            deal_item_id=item.deal_item_id,
            product_id=item.product_id,
            product_name=item.product_name,
            unit_price=item.unit_price,
            quantity=item.quantity,
            line_total=item.line_total,
            tax_percent=item.tax_percent,
            tax_amount=item.tax_amount,
        )


def _person_name(user: "User | None") -> str | None:
    return f"{user.first_name} {user.last_name}" if user is not None else None


def _pickup_point(order: "Order") -> "Deal | None":
    if order.delivery_option == DeliveryOption.SELF_PICKUP or order.returned_at is not None:
        return order.deal
    return None


def _collection_progress(order: "Order") -> dict[str, Any]:
    attempts_left = collection_attempts_left(order)
    return {
        "collection_awaiting": order.is_collectable,
        "collection_locked": attempts_left == 0,
        "collection_attempts_left": attempts_left,
        "returned_at": order.returned_at,
    }


class OrderCollectionRead(BaseReadSchema):
    collection_awaiting: bool
    collection_locked: bool
    collection_attempts_left: int | None
    returned_at: datetime | None


class OrderHandoverRead(OrderCollectionRead):
    id: UUID
    status: OrderStatus
    delivery_option: DeliveryOption | None
    pickup_awaiting: bool = False
    pickup_locked: bool = False
    pickup_attempts_left: int | None = None


class OrderRead(OrderHandoverRead):
    collection_otp: str | None = None
    handover_otp: str | None = None
    handover_otp_expires_at: datetime | None = None
    order_number: str
    order_type: OrderType
    deal_id: UUID | None
    business_id: UUID | None
    customer_id: UUID
    promoter_id: UUID | None
    representative_id: UUID | None
    representative_name: str | None
    delivery_fee: Decimal
    payment_method: PaymentMethod
    expected_delivery_date: date | None
    expected_delivery_from: time | None
    expected_delivery_to: time | None
    customer_name: str
    customer_phone: str | None
    shipping_address: str | None
    shipping_latitude: float | None
    shipping_longitude: float | None
    shipping_village_id: UUID | None
    pickup_location: str | None
    pickup_latitude: float | None
    pickup_longitude: float | None
    notes: str | None
    currency: str
    tax_amount: Decimal
    total_amount: Decimal
    platform_fee_percent: Decimal
    platform_fee_amount: Decimal
    commission_percent: Decimal
    commission_amount: Decimal
    gateway_charge_percent: Decimal
    participation_commission_percent: Decimal
    participation_commission_amount: Decimal
    cancellation_reason: str | None
    cancelled_at: datetime | None
    items: list[OrderItemRead]
    payment: OrderPaymentRead | None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_order(cls, order: "Order") -> "OrderRead":
        pickup = _pickup_point(order)
        return cls(
            **_collection_progress(order),
            id=order.id,
            order_number=order.order_number,
            order_type=order.order_type,
            deal_id=order.deal_id,
            business_id=order.business_id,
            customer_id=order.customer_id,
            promoter_id=order.promoter_id,
            representative_id=order.representative_id,
            representative_name=_person_name(order.representative),
            delivery_option=order.delivery_option,
            delivery_fee=order.delivery_fee,
            payment_method=order.payment_method,
            expected_delivery_date=order.expected_delivery_date,
            expected_delivery_from=order.expected_delivery_from,
            expected_delivery_to=order.expected_delivery_to,
            status=order.status,
            customer_name=order.customer_name,
            customer_phone=order.customer_phone,
            shipping_address=order.shipping_address,
            shipping_latitude=order.shipping_latitude,
            shipping_longitude=order.shipping_longitude,
            shipping_village_id=order.shipping_village_id,
            pickup_location=pickup.hub_location if pickup else None,
            pickup_latitude=pickup.hub_latitude if pickup else None,
            pickup_longitude=pickup.hub_longitude if pickup else None,
            notes=order.notes,
            currency=order.currency,
            tax_amount=order.tax_amount,
            total_amount=order.total_amount,
            platform_fee_percent=order.platform_fee_percent,
            platform_fee_amount=order.platform_fee_amount,
            commission_percent=order.commission_percent,
            commission_amount=order.commission_amount,
            gateway_charge_percent=order.gateway_charge_percent,
            participation_commission_percent=order.participation_commission_percent,
            participation_commission_amount=order.participation_commission_amount,
            cancellation_reason=order.cancellation_reason,
            cancelled_at=order.cancelled_at,
            items=[OrderItemRead.from_item(item) for item in order.items],
            payment=(
                OrderPaymentRead.model_validate(order.payment)
                if order.payment is not None
                else None
            ),
            created_at=order.created_at,
            updated_at=order.updated_at,
        )


class HostedOrderRead(OrderHandoverRead):
    order_number: str
    deal_id: UUID | None
    customer_name: str
    representative_name: str | None
    payment_method: PaymentMethod
    currency: str
    total_amount: Decimal
    participation_commission_amount: Decimal
    cancellation_reason: str | None
    items: list[OrderItemRead]
    created_at: datetime

    @classmethod
    def from_order(cls, order: "Order") -> "HostedOrderRead":
        return cls(
            **_collection_progress(order),
            id=order.id,
            status=order.status,
            delivery_option=order.delivery_option,
            order_number=order.order_number,
            deal_id=order.deal_id,
            customer_name=order.customer_name,
            representative_name=_person_name(order.representative),
            payment_method=order.payment_method,
            currency=order.currency,
            total_amount=order.total_amount,
            participation_commission_amount=order.participation_commission_amount,
            cancellation_reason=order.cancellation_reason,
            items=[OrderItemRead.from_item(item) for item in order.items],
            created_at=order.created_at,
        )


class RepresentedOrderRead(OrderCollectionRead):
    id: UUID
    collection_otp: str | None = None
    order_number: str
    status: OrderStatus
    buyer_id: UUID
    buyer_name: str | None
    delivery_option: DeliveryOption | None
    payment_method: PaymentMethod
    expected_delivery_date: date | None
    expected_delivery_from: time | None
    expected_delivery_to: time | None
    shipping_address: str | None
    shipping_latitude: float | None
    shipping_longitude: float | None
    pickup_location: str | None
    pickup_latitude: float | None
    pickup_longitude: float | None
    currency: str
    total_amount: Decimal
    items: list[OrderItemRead]
    created_at: datetime

    @classmethod
    def from_order(cls, order: "Order", buyer: "User | None") -> "RepresentedOrderRead":
        pickup = _pickup_point(order)
        return cls(
            **_collection_progress(order),
            id=order.id,
            order_number=order.order_number,
            status=order.status,
            buyer_id=order.customer_id,
            buyer_name=_person_name(buyer),
            delivery_option=order.delivery_option,
            payment_method=order.payment_method,
            expected_delivery_date=order.expected_delivery_date,
            expected_delivery_from=order.expected_delivery_from,
            expected_delivery_to=order.expected_delivery_to,
            shipping_address=order.shipping_address,
            shipping_latitude=order.shipping_latitude,
            shipping_longitude=order.shipping_longitude,
            pickup_location=pickup.hub_location if pickup else None,
            pickup_latitude=pickup.hub_latitude if pickup else None,
            pickup_longitude=pickup.hub_longitude if pickup else None,
            currency=order.currency,
            total_amount=order.total_amount,
            items=[OrderItemRead.from_item(item) for item in order.items],
            created_at=order.created_at,
        )
