from app.core.database import SessionLocal
from app.services.business_location_reminder_service import BusinessLocationReminderService


def remind_business_locations() -> int:
    with SessionLocal() as db:
        return BusinessLocationReminderService(db).remind_owners()


if __name__ == "__main__":
    print(f"Reminded the owners of {remind_business_locations()} business(es) without a location")
