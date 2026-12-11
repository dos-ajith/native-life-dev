from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.realtime.publisher import RealtimePublisher
from app.repositories.activity_log_repository import ActivityLogRepository
from app.repositories.business_repository import BusinessRepository
from app.services.activity_log_service import ActivityLogService
from app.services.business_service import ENTITY_TYPE
from app.services.notification_service import NotificationService


class BusinessLocationReminderService:
    def __init__(self, db: Session, publisher: RealtimePublisher | None = None) -> None:
        self._businesses = BusinessRepository(db)
        self._activity_log_entries = ActivityLogRepository(db)
        self._notifications = NotificationService(db, publisher)
        self._activity_logs = ActivityLogService(db)

    def remind_owners(self) -> int:
        businesses = self._businesses.list_active_without_location()
        reminded = self._activity_log_entries.logged_entity_ids(
            ActivityAction.BUSINESS_LOCATION_REMINDED, [business.id for business in businesses]
        )
        pending = [business for business in businesses if business.id not in reminded]
        for business in pending:
            self._notifications.notify_business_location_required(
                business.owner_id, business.id, business.name
            )
            self._activity_logs.log(
                actor=None,
                action=ActivityAction.BUSINESS_LOCATION_REMINDED,
                entity_type=ENTITY_TYPE,
                entity_id=business.id,
                metadata={"owner_id": str(business.owner_id)},
            )
        return len(pending)
