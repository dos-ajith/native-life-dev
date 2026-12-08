from app.core.database import SessionLocal
from app.services.app_formatting_service import refresh_datetime_formats
from app.services.app_timezone_service import refresh_app_timezone
from app.services.offer_sources import offer_sources
from app.services.offer_timeout_service import OfferTimeoutService
from app.services.push_publisher import get_push_publisher


def process_offer_timeouts() -> int:
    with SessionLocal() as db:
        refresh_app_timezone(db)
        refresh_datetime_formats(db)
        return OfferTimeoutService(db, offer_sources(db)).process_overdue()


def main() -> None:
    try:
        advanced = process_offer_timeouts()
    finally:
        get_push_publisher().shutdown()
    print(f"Moved on {advanced} unanswered request(s)")


if __name__ == "__main__":
    main()
