from uuid import UUID

from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import (
    AuthorizationError,
    BusinessRuleError,
    ConflictError,
    NotFoundError,
)
from app.core.messages import RatingMessages, RatingReportMessages
from app.core.timezone import naive_app_now
from app.models.rating import Rating
from app.models.rating_report import RatingReport, RatingReportOutcome
from app.models.user import User
from app.repositories.gis_village_repository import GisVillageRepository
from app.repositories.rating_report_repository import RatingReportRepository, ReportedRating
from app.repositories.rating_repository import RatingRepository
from app.schemas.pagination import PaginationParams
from app.schemas.rating_report import (
    RatingReportDismiss,
    RatingReportListQuery,
    RatingReportPersonRead,
    RatingReportRead,
    RatingReportUphold,
    RatingReportVillageRead,
    ReportedRatingRead,
    status_of,
)
from app.services.activity_log_service import ActivityLogService
from app.services.authorization_service import is_super_admin
from app.services.notification_service import NotificationService
from app.services.rating_service import ENTITY_TYPE, target_id_of

REPORT_ENTITY_TYPE = "rating_report"


def _person(user: User) -> RatingReportPersonRead:
    return RatingReportPersonRead(id=user.id, name=f"{user.first_name} {user.last_name}")


class RatingModerationService:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._reports = RatingReportRepository(db)
        self._ratings = RatingRepository(db)
        self._villages = GisVillageRepository(db)
        self._notifications = NotificationService(db)
        self._activity_logs = ActivityLogService(db)

    def list_page(
        self, admin: User, query: RatingReportListQuery, params: PaginationParams
    ) -> tuple[list[RatingReportRead], int]:
        village_id = None
        if not is_super_admin(admin):
            village_id = self._villages.get_id_by_native_admin(admin.id)
            if village_id is None:
                return [], 0
        reported, total = self._reports.list_reported(village_id, query, params)
        return [self._read(item) for item in reported], total

    def get(self, report_id: UUID, admin: User) -> RatingReportRead:
        return self._read(self._visible(report_id, admin))

    def uphold(self, report_id: UUID, payload: RatingReportUphold, admin: User) -> RatingReportRead:
        report, rating = self._open_for_decision(report_id, admin)
        if payload.hide_comment:
            self._hide_comment(rating, payload.note, admin)
        if payload.invalidate:
            self._invalidate(rating, payload.note, admin)
        self._resolve(report, RatingReportOutcome.UPHELD, payload.note, admin)
        if payload.hide_comment:
            self._log_rating(ActivityAction.RATING_COMMENT_HIDDEN, rating, report, admin)
        if payload.invalidate:
            self._log_rating(ActivityAction.RATING_INVALIDATED, rating, report, admin)
        return self._finish(report, ActivityAction.RATING_REPORT_UPHELD, admin)

    def dismiss(
        self, report_id: UUID, payload: RatingReportDismiss, admin: User
    ) -> RatingReportRead:
        report, _ = self._open_for_decision(report_id, admin)
        self._resolve(report, RatingReportOutcome.DISMISSED, payload.note, admin)
        return self._finish(report, ActivityAction.RATING_REPORT_DISMISSED, admin)

    def _open_for_decision(self, report_id: UUID, admin: User) -> tuple[RatingReport, Rating]:
        self._visible(report_id, admin)
        report = self._reports.get_for_update(report_id)
        rating = self._ratings.get(report.rating_id, for_update=True) if report else None
        if report is None or rating is None:
            raise NotFoundError(RatingReportMessages.NOT_FOUND)
        if admin.id in (report.reporter_id, rating.rater_id):
            raise AuthorizationError(RatingReportMessages.OWN_REVIEW)
        if report.outcome is not None:
            raise ConflictError(RatingReportMessages.ALREADY_RESOLVED)
        return report, rating

    def _hide_comment(self, rating: Rating, reason: str, admin: User) -> None:
        if rating.comment is None:
            raise BusinessRuleError(RatingMessages.NO_COMMENT)
        rating.comment_hidden_at = naive_app_now()
        rating.comment_hidden_by = admin.id
        rating.comment_hidden_reason = reason

    def _invalidate(self, rating: Rating, reason: str, admin: User) -> None:
        rating.invalidated_at = naive_app_now()
        rating.invalidated_by = admin.id
        rating.invalidation_reason = reason

    def _resolve(
        self, report: RatingReport, outcome: RatingReportOutcome, note: str, admin: User
    ) -> None:
        report.outcome = outcome
        report.resolved_at = naive_app_now()
        report.resolved_by_id = admin.id
        report.resolution_note = note
        self._db.commit()

    def _finish(self, report: RatingReport, action: str, admin: User) -> RatingReportRead:
        self._activity_logs.log(
            actor=admin,
            action=action,
            entity_type=REPORT_ENTITY_TYPE,
            entity_id=report.id,
            metadata={"rating_id": str(report.rating_id), "note": report.resolution_note},
        )
        self._notifications.notify_rating_report_resolved(
            report.reporter_id,
            admin.id,
            report.rating_id,
            upheld=report.outcome == RatingReportOutcome.UPHELD,
            note=report.resolution_note,
        )
        return self.get(report.id, admin)

    def _visible(self, report_id: UUID, admin: User) -> ReportedRating:
        reported = self._reports.get_reported(report_id)
        if reported is None or not self._covers(admin, reported.report.village_id):
            raise NotFoundError(RatingReportMessages.NOT_FOUND)
        return reported

    def _covers(self, admin: User, village_id: UUID | None) -> bool:
        if is_super_admin(admin):
            return True
        return (
            village_id is not None
            and self._villages.get_id_by_native_admin(admin.id) == village_id
        )

    def _log_rating(self, action: str, rating: Rating, report: RatingReport, admin: User) -> None:
        self._activity_logs.log(
            actor=admin,
            action=action,
            entity_type=ENTITY_TYPE,
            entity_id=rating.id,
            metadata={"subject_type": rating.subject_type.value, "report_id": str(report.id)},
        )

    def _read(self, reported: ReportedRating) -> RatingReportRead:
        report = reported.report
        rating = report.rating
        return RatingReportRead(
            id=report.id,
            status=status_of(report),
            reason=report.reason,
            reported_at=report.created_at,
            reporter=_person(report.reporter),
            village=(
                RatingReportVillageRead(id=report.village.id, name=report.village.name)
                if report.village is not None
                else None
            ),
            rating=ReportedRatingRead(
                id=rating.id,
                subject_type=rating.subject_type,
                target_id=target_id_of(rating),
                target_name=reported.target_name,
                score=rating.score,
                comment=rating.comment,
                comment_hidden=rating.comment_hidden_at is not None,
                invalid=rating.invalidated_at is not None,
                created_at=rating.created_at,
                rater=RatingReportPersonRead(id=rating.rater_id, name=reported.rater_name),
                order_id=rating.order_id,
                order_number=reported.order_number,
                booking_id=rating.booking_id,
                booking_number=reported.booking_number,
            ),
            outcome=report.outcome,
            resolved_at=report.resolved_at,
            resolved_by=_person(report.resolved_by) if report.resolved_by is not None else None,
            resolution_note=report.resolution_note,
        )
