from app.core.config import get_settings
from app.core.database import SessionLocal
from app.core.payments import get_payment_gateway
from app.plugins.bootstrap import load_plugin_registry
from app.services.app_formatting_service import refresh_datetime_formats
from app.services.app_timezone_service import refresh_app_timezone
from app.services.order_payment_service import OrderPaymentService
from app.services.push_publisher import get_push_publisher


def close_unpaid_orders() -> int:
    settings = get_settings()
    with SessionLocal() as db:
        refresh_app_timezone(db)
        refresh_datetime_formats(db)
        registry = load_plugin_registry(db, settings)
        return OrderPaymentService(
            db, get_payment_gateway(settings), registry
        ).expire_overdue_holds()


def run_unpaid_orders() -> None:
    print(f"Settled {close_unpaid_orders()} online order(s) past their payment deadline")


def main() -> None:
    try:
        run_unpaid_orders()
    finally:
        get_push_publisher().shutdown()


if __name__ == "__main__":
    main()
