import enum
from datetime import datetime
from typing import Annotated, Self
from uuid import UUID

from pydantic import BaseModel, Field, model_validator

from app.core.messages import RatingReportMessages
from app.models.rating import RatingSubject
from app.models.rating_report import REPORT_REASON_LENGTH, RatingReport, RatingReportOutcome
from app.schemas.rating import ModerationReason
from app.schemas.validators import NonBlankStr


class RatingReportStatus(enum.StrEnum):
    OPEN = "open"
    RESOLVED = "resolved"


def status_of(report: RatingReport) -> RatingReportStatus:
    return RatingReportStatus.OPEN if report.outcome is None else RatingReportStatus.RESOLVED


class RatingReportCreate(BaseModel):
    reason: Annotated[NonBlankStr, Field(max_length=REPORT_REASON_LENGTH)]


class RatingReportUphold(BaseModel):
    hide_comment: bool = False
    invalidate: bool = False
    note: ModerationReason

    @model_validator(mode="after")
    def require_an_action(self) -> Self:
        if not self.hide_comment and not self.invalidate:
            raise ValueError(RatingReportMessages.ACTION_REQUIRED)
        return self


class RatingReportDismiss(BaseModel):
    note: ModerationReason


class RatingReportListQuery(BaseModel):
    status: RatingReportStatus = RatingReportStatus.OPEN
    subject_type: RatingSubject | None = None


class ReceivedRatingListQuery(BaseModel):
    subject_type: RatingSubject | None = None


class OwnRatingReportRead(BaseModel):
    status: RatingReportStatus
    reason: str
    reported_at: datetime
    outcome: RatingReportOutcome | None
    resolved_at: datetime | None
    resolution_note: str | None

    @classmethod
    def from_report(cls, report: RatingReport) -> Self:
        return cls(
            status=status_of(report),
            reason=report.reason,
            reported_at=report.created_at,
            outcome=report.outcome,
            resolved_at=report.resolved_at,
            resolution_note=report.resolution_note,
        )


class ReceivedRatingRead(BaseModel):
    id: UUID
    subject_type: RatingSubject
    target_id: UUID
    target_name: str
    score: int
    comment: str | None
    comment_hidden: bool
    invalid: bool
    created_at: datetime
    report: OwnRatingReportRead | None


class RatingReportPersonRead(BaseModel):
    id: UUID
    name: str


class RatingReportVillageRead(BaseModel):
    id: UUID
    name: str


class ReportedRatingRead(BaseModel):
    id: UUID
    subject_type: RatingSubject
    target_id: UUID
    target_name: str
    score: int
    comment: str | None
    comment_hidden: bool
    invalid: bool
    created_at: datetime
    rater: RatingReportPersonRead
    order_id: UUID | None
    order_number: str | None
    booking_id: UUID | None
    booking_number: str | None


class RatingReportRead(BaseModel):
    id: UUID
    status: RatingReportStatus
    reason: str
    reported_at: datetime
    reporter: RatingReportPersonRead
    village: RatingReportVillageRead | None
    rating: ReportedRatingRead
    outcome: RatingReportOutcome | None
    resolved_at: datetime | None
    resolved_by: RatingReportPersonRead | None
    resolution_note: str | None
