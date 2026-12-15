import logging
import sys
from collections.abc import Callable

from app.core.database import SessionLocal
from app.core.timezone import app_now
from app.services.app_timezone_service import refresh_app_timezone
from app.services.finance_settings_service import FinanceSettingsService
from app.services.push_publisher import get_push_publisher
from app.services.scheduled_jobs import ScheduledJob, due_jobs
from scripts.close_unpaid_orders import run_unpaid_orders
from scripts.expire_deals import expire_deals
from scripts.expire_delivery_requests import run_expire_delivery_requests
from scripts.process_offer_timeouts import run_offer_jobs
from scripts.remind_business_locations import remind_business_locations
from scripts.send_dues_statements import run_statement_jobs

logger = logging.getLogger("app.scheduler")


def run_expire_deals() -> None:
    print(f"Expired {expire_deals()} deal(s) awaiting acceptance past their deadline")


def run_business_location_reminders() -> None:
    print(f"Reminded the owners of {remind_business_locations()} business(es) without a location")


JOB_RUNNERS: dict[ScheduledJob, Callable[[], None]] = {
    ScheduledJob.OFFER_TIMEOUTS: run_offer_jobs,
    ScheduledJob.UNPAID_ORDERS: run_unpaid_orders,
    ScheduledJob.EXPIRE_DEALS: run_expire_deals,
    ScheduledJob.EXPIRE_DELIVERY_REQUESTS: run_expire_delivery_requests,
    ScheduledJob.DUES_STATEMENTS: run_statement_jobs,
    ScheduledJob.BUSINESS_LOCATION_REMINDERS: run_business_location_reminders,
}


def jobs_due_now() -> list[ScheduledJob]:
    with SessionLocal() as db:
        refresh_app_timezone(db)
        return due_jobs(app_now(), FinanceSettingsService(db).payout_frequency())


def run_jobs(jobs: list[ScheduledJob]) -> list[ScheduledJob]:
    failed: list[ScheduledJob] = []
    for job in jobs:
        print(f"[{job.value}]")
        try:
            JOB_RUNNERS[job]()
        except Exception:
            logger.exception("Scheduled job %s failed", job.value)
            failed.append(job)
    return failed


def main() -> int:
    logging.basicConfig(level=logging.INFO)
    try:
        failed = run_jobs(jobs_due_now())
    finally:
        get_push_publisher().shutdown()
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
