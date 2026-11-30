from app.models.order import Order, PaymentMethod
from app.models.payment_status import PaymentStatus


def refund_amount_due(order: Order) -> str | None:
    payment = order.payment
    if order.payment_method != PaymentMethod.ONLINE or payment is None:
        return None
    if payment.status != PaymentStatus.PAID:
        return None
    return f"{payment.total_amount} {payment.currency}"
