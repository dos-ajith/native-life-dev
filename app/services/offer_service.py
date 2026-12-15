from collections.abc import Collection, Sequence
from dataclasses import dataclass
from datetime import timedelta
from uuid import UUID, uuid4

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import ConflictError
from app.core.messages import OfferMessages
from app.core.timezone import naive_app_now
from app.models.offer import Offer, OfferKind, OfferStatus
from app.models.user import User
from app.repositories.offer_repository import OfferRepository
from app.services.activity_log_service import ActivityLogService
from app.services.escalation_service import EscalationService
from app.services.ranking import ResponseHistory

ENTITY_TYPE = "offer"
RESPONSE_HISTORY_WINDOW = timedelta(days=90)
ANSWERED_STATUSES = (OfferStatus.ACCEPTED, OfferStatus.REJECTED)


@dataclass(frozen=True)
class OfferCandidate:
    user_id: UUID
    business_id: UUID | None = None
    distance_km: float = 0.0

    @property
    def id(self) -> UUID:
        return self.business_id or self.user_id


def picked_first(
    candidates: Sequence[OfferCandidate], picked_id: UUID | None
) -> list[OfferCandidate]:
    return sorted(candidates, key=lambda candidate: candidate.id != picked_id)


class OfferService:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._offers = OfferRepository(db)
        self._escalations = EscalationService(db)
        self._activity_logs = ActivityLogService(db)

    def start(
        self,
        kind: OfferKind,
        subject_id: UUID,
        ranked_candidates: Sequence[OfferCandidate],
        window: timedelta,
        actor: User | None,
    ) -> Offer | None:
        if self._offers.get_pending(kind, subject_id) is not None:
            raise ConflictError(OfferMessages.ALREADY_PENDING)
        try:
            offer = self._offer_next(kind, subject_id, uuid4(), ranked_candidates, window)
            self._db.commit()
        except IntegrityError as exc:
            self._db.rollback()
            raise ConflictError(OfferMessages.ALREADY_PENDING) from exc
        self._log_sent(offer, actor)
        return offer

    def accept(self, kind: OfferKind, subject_id: UUID, actor: User) -> Offer:
        offer = self._answer(kind, subject_id, actor.id, OfferStatus.ACCEPTED)
        escalations = self._escalations.resolve_accepted(kind, subject_id)
        self._db.commit()
        self._log(actor, ActivityAction.OFFER_ACCEPTED, offer)
        self._escalations.log_accepted(escalations, actor)
        return offer

    def reject(
        self,
        kind: OfferKind,
        subject_id: UUID,
        ranked_candidates: Sequence[OfferCandidate],
        window: timedelta,
        actor: User,
    ) -> Offer | None:
        offer = self._answer(kind, subject_id, actor.id, OfferStatus.REJECTED)
        next_offer = self._offer_next(kind, subject_id, offer.search_id, ranked_candidates, window)
        self._db.commit()
        self._log(actor, ActivityAction.OFFER_REJECTED, offer)
        self._log_sent(next_offer, None)
        return next_offer

    def pass_on(
        self,
        kind: OfferKind,
        subject_id: UUID,
        candidate_id: UUID,
        ranked_candidates: Sequence[OfferCandidate],
        window: timedelta,
        actor: User,
    ) -> Offer | None:
        offer = self._answer(kind, subject_id, candidate_id, OfferStatus.WITHDRAWN)
        next_offer = self._offer_next(kind, subject_id, offer.search_id, ranked_candidates, window)
        self._db.commit()
        self._log(actor, ActivityAction.OFFER_WITHDRAWN, offer)
        self._log_sent(next_offer, None)
        return next_offer

    def expire(
        self, offer_id: UUID, ranked_candidates: Sequence[OfferCandidate], window: timedelta
    ) -> Offer | None:
        offer = self._offers.expire(offer_id, naive_app_now())
        if offer is None:
            self._db.rollback()
            raise ConflictError(OfferMessages.NOT_OPEN)
        next_offer = self._offer_next(
            offer.kind, offer.subject_id, offer.search_id, ranked_candidates, window
        )
        self._db.commit()
        self._log(None, ActivityAction.OFFER_EXPIRED, offer)
        self._log_sent(next_offer, None)
        return next_offer

    def withdraw(self, kind: OfferKind, subject_id: UUID, actor: User | None) -> bool:
        offer = self._offers.withdraw(kind, subject_id, naive_app_now())
        self._db.commit()
        if offer is None:
            return False
        self._log(actor, ActivityAction.OFFER_WITHDRAWN, offer)
        return True

    def response_histories(
        self, kind: OfferKind, candidate_ids: Collection[UUID]
    ) -> dict[UUID, ResponseHistory]:
        counts = self._offers.status_counts(
            kind, candidate_ids, naive_app_now() - RESPONSE_HISTORY_WINDOW
        )
        histories = {}
        for candidate_id in {candidate_id for candidate_id, _ in counts}:
            missed = counts.get((candidate_id, OfferStatus.EXPIRED), 0)
            answered = sum(counts.get((candidate_id, status), 0) for status in ANSWERED_STATUSES)
            histories[candidate_id] = ResponseHistory(received=answered + missed, missed=missed)
        return histories

    def accepted_counts(
        self, kind: OfferKind, candidate_ids: Collection[UUID]
    ) -> dict[UUID, int]:
        counts = self._offers.status_counts(
            kind, candidate_ids, naive_app_now() - RESPONSE_HISTORY_WINDOW
        )
        return {
            candidate_id: count
            for (candidate_id, status), count in counts.items()
            if status == OfferStatus.ACCEPTED
        }

    def _answer(
        self, kind: OfferKind, subject_id: UUID, candidate_id: UUID, status: OfferStatus
    ) -> Offer:
        offer = self._offers.answer(kind, subject_id, candidate_id, status, naive_app_now())
        if offer is None:
            self._db.rollback()
            raise ConflictError(OfferMessages.NOT_OPEN)
        return offer

    def _offer_next(
        self,
        kind: OfferKind,
        subject_id: UUID,
        search_id: UUID,
        ranked_candidates: Sequence[OfferCandidate],
        window: timedelta,
    ) -> Offer | None:
        offered = self._offers.offered_candidate_ids(search_id)
        candidate = next(
            (ranked for ranked in ranked_candidates if ranked.user_id not in offered), None
        )
        if candidate is None:
            return None
        now = naive_app_now()
        return self._offers.add(
            Offer(
                kind=kind,
                subject_id=subject_id,
                search_id=search_id,
                candidate_id=candidate.user_id,
                business_id=candidate.business_id,
                offered_at=now,
                expires_at=now + window,
            )
        )

    def _log_sent(self, offer: Offer | None, actor: User | None) -> None:
        if offer is not None:
            self._log(actor, ActivityAction.OFFER_SENT, offer)

    def _log(self, actor: User | None, action: str, offer: Offer) -> None:
        metadata = {
            "kind": offer.kind.value,
            "subject_id": str(offer.subject_id),
            "candidate_id": str(offer.candidate_id),
        }
        if offer.business_id is not None:
            metadata["business_id"] = str(offer.business_id)
        self._activity_logs.log(
            actor=actor,
            action=action,
            entity_type=ENTITY_TYPE,
            entity_id=offer.id,
            metadata=metadata,
        )
