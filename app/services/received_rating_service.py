from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.core.messages import RatingMessages, RatingReportMessages
from app.models.rating import Rating
from app.models.rating_report import RatingReport
from app.models.user import User
from app.models.user_native_place import NativePlaceSlot
from app.repositories.business_repository import BusinessRepository
from app.repositories.deal_repository import DealRepository
from app.repositories.gis_village_repository import GisVillageRepository
from app.repositories.rating_report_repository import RatingReportRepository, ReceivedRating
from app.repositories.user_native_place_repository import UserNativePlaceRepository
from app.schemas.pagination import PaginationParams
from app.schemas.rating_report import (
    OwnRatingReportRead,
    RatingReportCreate,
    ReceivedRatingListQuery,
    ReceivedRatingRead,
)
from app.services.activity_log_service import ActivityLogService
from app.services.notification_service import NotificationService
from app.services.rating_moderation_service import REPORT_ENTITY_TYPE
from app.services.rating_service import target_id_of


class ReceivedRatingService:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._reports = RatingReportRepository(db)
        self._businesses = BusinessRepository(db)
        self._deals = DealRepository(db)
        self._places = UserNativePlaceRepository(db)
        self._villages = GisVillageRepository(db)
        self._notifications = NotificationService(db)
        self._activity_logs = ActivityLogService(db)

    def list_page(
        self, actor: User, query: ReceivedRatingListQuery, params: PaginationParams
    ) -> tuple[list[ReceivedRatingRead], int]:
        received, total = self._reports.list_received(actor.id, query.subject_type, params)
        return [self._read(item) for item in received], total

    def report(
        self, rating_id: UUID, payload: RatingReportCreate, actor: User
    ) -> ReceivedRatingRead:
        received = self._received(rating_id, actor)
        if received.report is not None:
            raise ConflictError(RatingReportMessages.ALREADY_REPORTED)
        if received.rating.invalidated_at is not None:
            raise BusinessRuleError(RatingMessages.ALREADY_INVALID)
        village_id = self._village_of(received.rating, actor)
        try:
            report = self._reports.add(
                RatingReport(
                    rating_id=rating_id,
                    reporter_id=actor.id,
                    village_id=village_id,
                    reason=payload.reason,
                )
            )
            self._db.commit()
        except IntegrityError as exc:
            self._db.rollback()
            raise ConflictError(RatingReportMessages.ALREADY_REPORTED) from exc
        self._activity_logs.log(
            actor=actor,
            action=ActivityAction.RATING_REPORTED,
            entity_type=REPORT_ENTITY_TYPE,
            entity_id=report.id,
            metadata={
                "rating_id": str(rating_id),
                "village_id": str(village_id) if village_id is not None else None,
            },
        )
        self._notifications.notify_rating_reported(
            self._handling_admin_id(village_id, received.rating, actor), report.id
        )
        return self._read(self._received(rating_id, actor))

    def _received(self, rating_id: UUID, actor: User) -> ReceivedRating:
        received = self._reports.get_received(rating_id, actor.id)
        if received is None:
            raise NotFoundError(RatingMessages.NOT_FOUND)
        return received

    def _village_of(self, rating: Rating, actor: User) -> UUID | None:
        village_id = None
        if rating.business_id is not None:
            business = self._businesses.get_by_id(rating.business_id)
            village_id = business.village_id if business is not None else None
        elif rating.deal_id is not None:
            village_id = self._deals.primary_village_id(rating.deal_id)
        if village_id is not None:
            return village_id
        place = self._places.get_by_slot(actor.id, NativePlaceSlot.PRIMARY)
        return place.village_id if place is not None else None

    def _handling_admin_id(
        self, village_id: UUID | None, rating: Rating, reporter: User
    ) -> UUID | None:
        if village_id is None:
            return None
        village = self._villages.get_by_id_without_geometry(village_id)
        if village is None or village.native_admin_id in (reporter.id, rating.rater_id):
            return None
        return village.native_admin_id

    def _read(self, received: ReceivedRating) -> ReceivedRatingRead:
        rating, report = received.rating, received.report
        hidden = rating.comment_hidden_at is not None
        return ReceivedRatingRead(
            id=rating.id,
            subject_type=rating.subject_type,
            target_id=target_id_of(rating),
            target_name=received.target_name,
            score=rating.score,
            comment=None if hidden else rating.comment,
            comment_hidden=hidden,
            invalid=rating.invalidated_at is not None,
            created_at=rating.created_at,
            report=OwnRatingReportRead.from_report(report) if report is not None else None,
        )
