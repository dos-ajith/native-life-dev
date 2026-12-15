import enum
from datetime import datetime

from app.services.finance_settings_service import PayoutFrequency

MONDAY = 0
FIRST_DAY_OF_MONTH = 1
DUES_STATEMENT_HOUR = 9
BUSINESS_LOCATION_REMINDER_HOUR = 10


class ScheduledJob(enum.StrEnum):
    OFFER_TIMEOUTS = "offer_timeouts"
    UNPAID_ORDERS = "unpaid_orders"
    EXPIRE_DEALS = "expire_deals"
    EXPIRE_DELIVERY_REQUESTS = "expire_delivery_requests"
    DUES_STATEMENTS = "dues_statements"
    BUSINESS_LOCATION_REMINDERS = "business_location_reminders"


def due_jobs(now: datetime, payout_frequency: PayoutFrequency) -> list[ScheduledJob]:
    jobs = [ScheduledJob.OFFER_TIMEOUTS, ScheduledJob.UNPAID_ORDERS]
    if now.minute != 0:
        return jobs
    jobs += [ScheduledJob.EXPIRE_DEALS, ScheduledJob.EXPIRE_DELIVERY_REQUESTS]
    if now.hour == DUES_STATEMENT_HOUR and _is_payout_day(now, payout_frequency):
        jobs.append(ScheduledJob.DUES_STATEMENTS)
    if now.hour == BUSINESS_LOCATION_REMINDER_HOUR:
        jobs.append(ScheduledJob.BUSINESS_LOCATION_REMINDERS)
    return jobs


def _is_payout_day(now: datetime, payout_frequency: PayoutFrequency) -> bool:
    if payout_frequency is PayoutFrequency.MONTHLY:
        return now.day == FIRST_DAY_OF_MONTH
    return now.weekday() == MONDAY
