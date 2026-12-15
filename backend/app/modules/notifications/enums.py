"""The module's enums (DATABASE_SCHEMA §10)."""

from enum import StrEnum


class Channel(StrEnum):
    """Where a notification goes besides the app, which always keeps it (D-091)."""

    EMAIL = "email"
    PUSH = "push"


class DeliveryStatus(StrEnum):
    PENDING = "pending"
    SENT = "sent"
    # Not sent and never will be, such as push with no gateway or no device.
    SUPPRESSED = "suppressed"
    FAILED = "failed"


class PushPlatform(StrEnum):
    IOS = "ios"
    ANDROID = "android"
