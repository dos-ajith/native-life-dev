import enum


class StopState(enum.StrEnum):
    PENDING = "pending"
    OPEN = "open"
    DELIVERED = "delivered"
    FAILED = "failed"
    ATTEMPTED = "attempted"
