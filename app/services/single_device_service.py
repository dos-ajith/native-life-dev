import logging
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import ConflictError
from app.core.messages import AuthMessages, RealtimeMessages
from app.models.refresh_token import RefreshTokenRevokedReason
from app.models.user import User, UserType
from app.realtime.publisher import RealtimePublisher, get_realtime_publisher
from app.repositories.active_token_repository import ActiveTokenRepository
from app.repositories.device_token_repository import DeviceTokenRepository
from app.repositories.refresh_token_repository import RefreshTokenRepository
from app.services.activity_log_service import ActivityLogService

ACTIVE_ON_ANOTHER_DEVICE_CODE = "active_on_another_device"
USER_ENTITY_TYPE = "user"

logger = logging.getLogger("app.auth")


class SingleDeviceService:
    def __init__(self, db: Session, publisher: RealtimePublisher | None = None) -> None:
        self._publisher = publisher or get_realtime_publisher()
        self._refresh_tokens = RefreshTokenRepository(db)
        self._active_tokens = ActiveTokenRepository(db)
        self._devices = DeviceTokenRepository(db)
        self._activity_logs = ActivityLogService(db)

    def claim(self, user: User, force_login: bool | None) -> list[UUID]:
        if force_login is None or user.user_type != UserType.PUBLIC:
            return []
        if not self._refresh_tokens.has_active_for_user(user.id):
            return []
        if not force_login:
            raise ConflictError(
                AuthMessages.ACTIVE_ON_ANOTHER_DEVICE,
                errors=[{"code": ACTIVE_ON_ANOTHER_DEVICE_CODE}],
            )
        revoked = self._refresh_tokens.revoke_all_for_user(
            user.id, RefreshTokenRevokedReason.SIGNED_IN_ELSEWHERE
        )
        self._active_tokens.deactivate_many(revoked)
        removed_devices = self._devices.delete_all_for_user(user.id)
        self._activity_logs.log(
            user,
            ActivityAction.OTHER_DEVICES_SIGNED_OUT,
            entity_type=USER_ENTITY_TYPE,
            entity_id=user.id,
            metadata={"sessions": len(revoked), "device_tokens": removed_devices},
        )
        return revoked

    def disconnect(self, revoked: list[UUID]) -> None:
        for jti in revoked:
            try:
                self._publisher.disconnect_token(jti, RealtimeMessages.SIGNED_IN_ELSEWHERE)
            except Exception:
                logger.exception("Failed to close WebSocket connections for revoked token")
