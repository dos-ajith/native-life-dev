from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.timezone import app_now
from app.models.refresh_token import RefreshToken


class RefreshTokenRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def add(self, token: RefreshToken) -> None:
        self._db.add(token)

    def get_by_hash_for_update(self, token_hash: str) -> RefreshToken | None:
        return self._db.scalar(
            select(RefreshToken).where(RefreshToken.token_hash == token_hash).with_for_update()
        )

    def revoke_for_access_token(self, access_token_jti: UUID) -> None:
        self._db.execute(
            update(RefreshToken)
            .where(
                RefreshToken.access_token_jti == access_token_jti,
                RefreshToken.revoked_at.is_(None),
            )
            .values(revoked_at=app_now())
        )

    def has_active_for_user(self, user_id: UUID) -> bool:
        return (
            self._db.scalar(
                select(RefreshToken.id)
                .where(
                    RefreshToken.user_id == user_id,
                    RefreshToken.revoked_at.is_(None),
                    RefreshToken.expires_at > app_now(),
                )
                .limit(1)
            )
            is not None
        )

    def revoke_all_for_user(self, user_id: UUID, reason: str | None = None) -> list[UUID]:
        return list(
            self._db.scalars(
                update(RefreshToken)
                .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
                .values(revoked_at=app_now(), revoked_reason=reason)
                .returning(RefreshToken.access_token_jti)
            )
        )
