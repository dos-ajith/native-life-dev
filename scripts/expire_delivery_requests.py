from app.core.database import SessionLocal
from app.services.app_formatting_service import refresh_datetime_formats
from app.services.app_timezone_service import refresh_app_timezone
from app.services.delivery_request_service import DeliveryRequestService
from app.services.push_publisher import get_push_publisher


def expire_delivery_requests() -> int:
    with SessionLocal() as db:
        refresh_app_timezone(db)
        refresh_datetime_formats(db)
        return DeliveryRequestService(db).expire_overdue()


def run_expire_delivery_requests() -> None:
    print(f"Expired {expire_delivery_requests()} unanswered delivery request(s)")


def main() -> None:
    try:
        run_expire_delivery_requests()
    finally:
        get_push_publisher().shutdown()


if __name__ == "__main__":
    main()
