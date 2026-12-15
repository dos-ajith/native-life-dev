from app.models.order import Order, PaymentMethod
from app.models.payment_status import PaymentStatus


def is_paid_online(order: Order) -> bool:
    payment = order.payment
    return (
        order.payment_method == PaymentMethod.ONLINE
        and payment is not None
        and payment.status == PaymentStatus.PAID
    )


def refund_amount_due(order: Order) -> str | None:
    payment = order.payment
    if payment is None or not is_paid_online(order):
        return None
    return f"{payment.total_amount} {payment.currency}"


def refund_after_return(order: Order) -> str | None:
    payment = order.payment
    if payment is None or not is_paid_online(order):
        return None
    return f"{payment.total_amount - order.delivery_fee} {payment.currency}"
