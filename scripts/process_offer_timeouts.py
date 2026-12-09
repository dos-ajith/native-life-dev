from app.core.database import SessionLocal
from app.services.app_formatting_service import refresh_datetime_formats
from app.services.app_timezone_service import refresh_app_timezone
from app.services.offer_sources import offer_sources
from app.services.offer_timeout_service import OfferTimeoutService
from app.services.partner_availability_service import PartnerAvailabilityService
from app.services.push_publisher import get_push_publisher
from app.services.route_run_scheduler import RouteRunScheduler


def schedule_route_runs() -> int:
    with SessionLocal() as db:
        refresh_app_timezone(db)
        refresh_datetime_formats(db)
        return RouteRunScheduler(db).schedule_due()


def process_offer_timeouts() -> int:
    with SessionLocal() as db:
        refresh_app_timezone(db)
        refresh_datetime_formats(db)
        return OfferTimeoutService(db, offer_sources(db)).process_overdue()


def take_silent_partners_offline() -> int:
    with SessionLocal() as db:
        refresh_app_timezone(db)
        refresh_datetime_formats(db)
        return PartnerAvailabilityService(db).take_stale_offline()


def main() -> None:
    try:
        scheduled = schedule_route_runs()
        advanced = process_offer_timeouts()
        offline = take_silent_partners_offline()
    finally:
        get_push_publisher().shutdown()
    print(f"Scheduled {scheduled} route run(s)")
    print(f"Moved on {advanced} unanswered request(s)")
    print(f"Took {offline} silent Delivery Partner(s) offline")


if __name__ == "__main__":
    main()
