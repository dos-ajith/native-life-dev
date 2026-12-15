from collections.abc import Sequence
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.core.messages import EscalationMessages
from app.core.timezone import naive_app_now
from app.models.escalation import Escalation, EscalationResolution
from app.models.offer import OfferKind
from app.models.rating import RatingSubject
from app.models.user import User
from app.plugins.registry import PluginRegistry
from app.repositories.business_repository import BusinessRepository
from app.repositories.escalation_repository import EscalationRepository
from app.repositories.gis_village_repository import GisVillageRepository
from app.repositories.offer_repository import OfferRepository
from app.repositories.rating_repository import RatingRepository
from app.repositories.user_repository import UserRepository
from app.schemas.escalation import (
    EscalationCandidateRead,
    EscalationListQuery,
    EscalationRead,
    EscalationResolverRead,
    EscalationStage,
    EscalationStatus,
    EscalationVillageRead,
)
from app.schemas.pagination import PaginationParams
from app.services.activity_log_service import ActivityLogService
from app.services.authorization_service import is_super_admin
from app.services.distance import rounded_km
from app.services.escalation_matters import escalation_matters
from app.services.escalation_service import ENTITY_TYPE
from app.services.offer_service import OfferCandidate

RATED_AS = {
    OfferKind.DEAL_PUBLICATION: RatingSubject.PROMOTER,
    OfferKind.DEAL_PARTICIPATION: RatingSubject.BUSINESS,
    OfferKind.INSTANT_DELIVERY: RatingSubject.DELIVERY_PARTNER,
    OfferKind.ROUTE_RUN: RatingSubject.DELIVERY_PARTNER,
}


def _full_name(user: User) -> str:
    return f"{user.first_name} {user.last_name}"


class EscalationQueueService:
    def __init__(self, db: Session, registry: PluginRegistry | None = None) -> None:
        self._db = db
        self._escalations = EscalationRepository(db)
        self._villages = GisVillageRepository(db)
        self._offers = OfferRepository(db)
        self._users = UserRepository(db)
        self._businesses = BusinessRepository(db)
        self._ratings = RatingRepository(db)
        self._matters = escalation_matters(db, registry)
        self._activity_logs = ActivityLogService(db)

    def list_page(
        self, admin: User, query: EscalationListQuery, params: PaginationParams
    ) -> tuple[list[EscalationRead], int]:
        village_id = None
        if not is_super_admin(admin):
            village_id = self._villages.get_id_by_native_admin(admin.id)
            if village_id is None:
                return [], 0
        escalations, total = self._escalations.list_page(village_id, query, params)
        return [self._read(escalation) for escalation in escalations], total

    def get(self, escalation_id: UUID, admin: User) -> EscalationRead:
        return self._read(self._visible(escalation_id, admin))

    def list_candidates(
        self, escalation_id: UUID, admin: User
    ) -> list[EscalationCandidateRead]:
        escalation = self._visible(escalation_id, admin)
        self._ensure_waiting(escalation)
        matter = self._matters[escalation.kind]
        return self._candidate_reads(escalation, matter.candidates(escalation.subject_id))

    def retry(self, escalation_id: UUID, admin: User) -> EscalationRead:
        escalation = self._visible(escalation_id, admin)
        self._ensure_waiting(escalation)
        if not self._matters[escalation.kind].candidates(escalation.subject_id):
            raise BusinessRuleError(EscalationMessages.NOBODY_ELIGIBLE)
        return self._restart(escalation, admin, None)

    def pick(self, escalation_id: UUID, candidate_id: UUID, admin: User) -> EscalationRead:
        escalation = self._visible(escalation_id, admin)
        self._ensure_waiting(escalation)
        candidates = self._matters[escalation.kind].candidates(escalation.subject_id)
        if candidate_id not in {candidate.id for candidate in candidates}:
            raise BusinessRuleError(EscalationMessages.CANDIDATE_NOT_ELIGIBLE)
        return self._restart(escalation, admin, candidate_id)

    def close(self, escalation_id: UUID, note: str, admin: User) -> EscalationRead:
        self._visible(escalation_id, admin)
        escalation = self._escalations.get(escalation_id, for_update=True)
        if escalation is None:
            raise NotFoundError(EscalationMessages.NOT_FOUND)
        if escalation.resolution is not None:
            self._db.rollback()
            raise ConflictError(EscalationMessages.ALREADY_RESOLVED)
        escalation.resolution = EscalationResolution.CLOSED
        escalation.resolved_at = naive_app_now()
        escalation.resolved_by_id = admin.id
        escalation.resolution_note = note
        self._db.commit()
        self._log(escalation, admin, ActivityAction.ESCALATION_CLOSED, {"note": note})
        return self.get(escalation_id, admin)

    def _restart(
        self, escalation: Escalation, admin: User, picked_id: UUID | None
    ) -> EscalationRead:
        escalation_id = escalation.id
        self._matters[escalation.kind].restart(escalation.subject_id, admin, picked_id)
        if picked_id is None:
            self._log(escalation, admin, ActivityAction.ESCALATION_RETRIED, {})
        else:
            self._log(
                escalation,
                admin,
                ActivityAction.ESCALATION_CANDIDATE_PICKED,
                {"candidate_id": str(picked_id)},
            )
        return self.get(escalation_id, admin)

    def _visible(self, escalation_id: UUID, admin: User) -> Escalation:
        escalation = self._escalations.get(escalation_id)
        if escalation is None or not self._covers(admin, escalation.village_id):
            raise NotFoundError(EscalationMessages.NOT_FOUND)
        return escalation

    def _covers(self, admin: User, village_id: UUID) -> bool:
        return (
            is_super_admin(admin)
            or self._villages.get_id_by_native_admin(admin.id) == village_id
        )

    def _ensure_waiting(self, escalation: Escalation) -> None:
        if escalation.resolution is not None:
            raise ConflictError(EscalationMessages.ALREADY_RESOLVED)
        stage = self._matters[escalation.kind].state(escalation.subject_id).stage
        if stage == EscalationStage.SEARCHING:
            raise ConflictError(EscalationMessages.ALREADY_SEARCHING)
        if stage == EscalationStage.ENDED:
            raise ConflictError(EscalationMessages.NOT_RETRYABLE)

    def _candidate_reads(
        self, escalation: Escalation, candidates: Sequence[OfferCandidate]
    ) -> list[EscalationCandidateRead]:
        averages = self._ratings.average_scores(
            RATED_AS[escalation.kind], [candidate.id for candidate in candidates]
        )
        answers = self._offers.last_statuses(escalation.kind, escalation.subject_id)
        users = {
            user.id: user
            for user in self._users.get_by_ids_including_deleted(
                [candidate.user_id for candidate in candidates]
            )
        }
        reads = []
        for candidate in candidates:
            user_name = _full_name(users[candidate.user_id])
            business = (
                self._businesses.get_by_id(candidate.business_id)
                if candidate.business_id is not None
                else None
            )
            reads.append(
                EscalationCandidateRead(
                    id=candidate.id,
                    name=business.name if business is not None else user_name,
                    owner_name=user_name if business is not None else None,
                    distance_km=rounded_km(candidate.distance_km),
                    average_rating=averages.get(candidate.id),
                    last_answer=answers.get(candidate.id),
                )
            )
        return reads

    def _read(self, escalation: Escalation) -> EscalationRead:
        state = self._matters[escalation.kind].state(escalation.subject_id)
        is_open = escalation.resolution is None
        resolver = escalation.resolved_by
        return EscalationRead(
            id=escalation.id,
            kind=escalation.kind,
            reason=state.reason,
            status=EscalationStatus.OPEN if is_open else EscalationStatus.RESOLVED,
            stage=state.stage if is_open else None,
            subject=state.subject,
            village=EscalationVillageRead(
                id=escalation.village_id, name=escalation.village.name
            ),
            raised_at=escalation.created_at,
            resolution=escalation.resolution,
            resolved_at=escalation.resolved_at,
            resolved_by=(
                EscalationResolverRead(id=resolver.id, name=_full_name(resolver))
                if resolver is not None
                else None
            ),
            resolution_note=escalation.resolution_note,
        )

    def _log(
        self, escalation: Escalation, admin: User, action: str, details: dict[str, str]
    ) -> None:
        self._activity_logs.log(
            actor=admin,
            action=action,
            entity_type=ENTITY_TYPE,
            entity_id=escalation.id,
            metadata={
                "kind": escalation.kind.value,
                "village_id": str(escalation.village_id),
                **details,
            },
        )
