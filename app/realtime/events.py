import enum
from datetime import datetime
from typing import Any, Literal, Self
from uuid import UUID, uuid4

from pydantic import AwareDatetime, BaseModel, Field, model_validator

from app.core.messages import RealtimeMessages
from app.core.timezone import app_now
from app.schemas.delivery_route import LocationAccuracy
from app.schemas.post import Latitude, Longitude


class ClientMessageType(enum.StrEnum):
    AUTH = "auth"
    PING = "ping"
    TYPING = "typing"
    DELIVERY_LOCATION = "delivery.location"


class ServerMessageType(enum.StrEnum):
    AUTH_OK = "auth.ok"
    PONG = "pong"
    DELIVERY_LOCATION_OK = "delivery.location.ok"
    DELIVERY_LOCATION_ERROR = "delivery.location.error"


class RealtimeEventType(enum.StrEnum):
    NOTIFICATION_CREATED = "notification.created"
    NOTIFICATION_READ = "notification.read"
    FOLLOW_REQUEST_CREATED = "follow_request.created"
    FOLLOW_REQUEST_ACCEPTED = "follow_request.accepted"
    FOLLOW_REQUEST_REMOVED = "follow_request.removed"
    ROLE_UPGRADE_REQUEST_CREATED = "role_upgrade_request.created"
    ROLE_UPGRADE_REQUEST_APPROVED = "role_upgrade_request.approved"
    ROLE_UPGRADE_REQUEST_REJECTED = "role_upgrade_request.rejected"
    PRESENCE_CHANGED = "presence.changed"
    DIRECT_MESSAGE_TYPING = "direct_message.typing"
    DIRECT_MESSAGE_CREATED = "direct_message.created"
    DIRECT_MESSAGES_READ = "direct_message.read"
    DIRECT_MESSAGE_DELETED = "direct_message.deleted"
    DIRECT_MESSAGE_HIDDEN = "direct_message.hidden"
    COMMUNITY_MESSAGE_CREATED = "community.message.created"
    COMMUNITY_MESSAGE_DELETED = "community.message.deleted"
    COMMUNITY_POST_CREATED = "community.post.created"
    COMMUNITY_POLL_CREATED = "community.poll.created"
    COMMUNITY_POLL_VOTED = "community.poll.voted"
    COMMUNITY_READ = "community.read"
    COMMUNITY_TYPING = "community.typing"
    DELIVERY_LOCATION_UPDATED = "delivery.location.updated"


class AuthMessage(BaseModel):
    type: Literal[ClientMessageType.AUTH]
    token: str = Field(min_length=1)


class TypingMessage(BaseModel):
    type: Literal[ClientMessageType.TYPING]
    user_id: UUID | None = None
    community_id: UUID | None = None
    is_typing: bool

    @model_validator(mode="after")
    def target_exactly_one(self) -> Self:
        if (self.user_id is None) == (self.community_id is None):
            raise ValueError(RealtimeMessages.TYPING_TARGET_REQUIRED)
        return self


class DeliveryLocationMessage(BaseModel):
    type: Literal[ClientMessageType.DELIVERY_LOCATION]
    route_id: UUID
    latitude: Latitude
    longitude: Longitude
    accuracy_m: LocationAccuracy | None = None
    recorded_at: AwareDatetime | None = None


class DeliveryLocationAck(BaseModel):
    type: Literal[ServerMessageType.DELIVERY_LOCATION_OK] = ServerMessageType.DELIVERY_LOCATION_OK
    route_id: UUID
    recorded_at: datetime


class DeliveryLocationErrorReply(BaseModel):
    type: Literal[ServerMessageType.DELIVERY_LOCATION_ERROR] = (
        ServerMessageType.DELIVERY_LOCATION_ERROR
    )
    route_id: UUID | None
    code: str
    message: str


class ClientMessage(BaseModel):
    type: str


class ControlMessage(BaseModel):
    type: ServerMessageType


class RealtimeEvent(BaseModel):
    type: str
    id: UUID = Field(default_factory=uuid4)
    occurred_at: datetime = Field(default_factory=app_now)
    data: dict[str, Any] = Field(default_factory=dict)
