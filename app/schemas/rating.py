from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from app.models.rating import (
    COMMENT_LENGTH,
    MAX_SCORE,
    MIN_SCORE,
    MODERATION_REASON_LENGTH,
    Rating,
    RatingSubject,
)

ModerationReason = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=MODERATION_REASON_LENGTH),
]


class RatingScore(BaseModel):
    score: int = Field(ge=MIN_SCORE, le=MAX_SCORE)
    comment: str | None = Field(default=None, max_length=COMMENT_LENGTH)

    @field_validator("comment")
    @classmethod
    def blank_comment_is_none(cls, value: str | None) -> str | None:
        return (value.strip() or None) if value is not None else None


class RatingCreate(RatingScore):
    subject_type: RatingSubject


class RatingModeration(BaseModel):
    reason: ModerationReason


class RatingRead(BaseModel):
    id: UUID
    subject_type: RatingSubject
    score: int
    comment: str | None
    comment_hidden: bool
    invalid: bool
    created_at: datetime

    @classmethod
    def from_rating(cls, rating: Rating) -> "RatingRead":
        return cls(
            id=rating.id,
            subject_type=rating.subject_type,
            score=rating.score,
            comment=rating.comment,
            comment_hidden=rating.comment_hidden_at is not None,
            invalid=rating.invalidated_at is not None,
            created_at=rating.created_at,
        )


class RatingSummaryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    average: float | None
    count: int


class RatingOption(BaseModel):
    subject_type: RatingSubject
    target_id: UUID
    target_name: str
    low_only: bool
    rating: RatingRead | None
