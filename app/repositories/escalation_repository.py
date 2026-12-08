from sqlalchemy.orm import Session

from app.models.escalation import Escalation


class EscalationRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def add(self, escalation: Escalation) -> Escalation:
        self._db.add(escalation)
        self._db.flush()
        return escalation
