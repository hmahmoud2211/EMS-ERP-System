"""Notifications, their deliveries, preferences, devices, and type settings (DATABASE_SCHEMA §10).

- `notifications`: one per recipient and event, at most (requirements §22). It keeps the type and
  the values its text shows, so the app renders it in the reader's language.
- `notification_deliveries`: its email and push deliveries, which the delivery job sends.
- `notification_preferences`: a user's email and push choices, per type; no row means on. The app
  always keeps the notification itself.
- `notification_type_settings`: an organization's choices, per type; no row means the type's
  defaults.
- `push_devices`: the app installations that may receive push, each tied to its sign-in session.
"""

import uuid
from datetime import datetime
from typing import Any, Final

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.auth.interface import AuthSession
from app.modules.notifications.enums import Channel, DeliveryStatus, PushPlatform
from app.modules.users.interface import User
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin
from app.shared.models.columns import enum_check
from app.shared.models.tenant import TenantMixin
from app.shared.services.notification_types import Priority

TYPE_CODE_MAX_LENGTH: Final = 80
LINK_MAX_LENGTH: Final = 200
TOKEN_MAX_LENGTH: Final = 500


class Notification(UuidPrimaryKeyMixin, TenantMixin, Base):
    __tablename__ = "notifications"

    recipient_user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(User.id))
    # The outbox event that raised it; events are deleted later, so this is no foreign key.
    event_id: Mapped[uuid.UUID]
    type_code: Mapped[str] = mapped_column(String(TYPE_CODE_MAX_LENGTH))
    params: Mapped[dict[str, Any]] = mapped_column(JSONB, server_default=text("'{}'::jsonb"))
    entity_type: Mapped[str | None] = mapped_column(String(100))
    entity_id: Mapped[uuid.UUID | None]
    link: Mapped[str | None] = mapped_column(String(LINK_MAX_LENGTH))
    priority: Mapped[str] = mapped_column(String(10))
    read_at: Mapped[datetime | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

    __table_args__ = (
        UniqueConstraint("organization_id", "id"),
        # Requirements §22: never twice for one event, type, and recipient.
        UniqueConstraint("event_id", "type_code", "recipient_user_id"),
        Index(None, "organization_id", "recipient_user_id", "created_at", "id"),
        Index(
            "ix_notifications_unread",
            "organization_id",
            "recipient_user_id",
            postgresql_where=text("read_at IS NULL"),
        ),
        enum_check("priority", Priority),
        CheckConstraint("jsonb_typeof(params) = 'object'", name="params_object"),
    )


class NotificationDelivery(UuidPrimaryKeyMixin, Base):
    __tablename__ = "notification_deliveries"

    notification_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(Notification.id, ondelete="CASCADE")
    )
    channel: Mapped[str] = mapped_column(String(10))
    status: Mapped[str] = mapped_column(String(12), server_default=DeliveryStatus.PENDING.value)
    attempts: Mapped[int] = mapped_column(SmallInteger, server_default="0")
    available_at: Mapped[datetime] = mapped_column(server_default=func.now())
    # The error's type name only, never a recipient's address.
    last_error: Mapped[str | None] = mapped_column(String(100))
    sent_at: Mapped[datetime | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

    __table_args__ = (
        UniqueConstraint("notification_id", "channel"),
        Index(
            "ix_notification_deliveries_due",
            "available_at",
            postgresql_where=text("status = 'pending'"),
        ),
        enum_check("channel", Channel),
        enum_check("status", DeliveryStatus),
        CheckConstraint("(status = 'sent') = (sent_at IS NOT NULL)", name="sent_at_matches"),
    )


class NotificationPreference(TimestampMixin, Base):
    __tablename__ = "notification_preferences"

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(User.id, ondelete="CASCADE"), primary_key=True
    )
    type_code: Mapped[str] = mapped_column(String(TYPE_CODE_MAX_LENGTH), primary_key=True)
    channel: Mapped[str] = mapped_column(String(10), primary_key=True)
    enabled: Mapped[bool]

    __table_args__ = (enum_check("channel", Channel),)


class NotificationTypeSetting(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, Base
):
    __tablename__ = "notification_type_settings"
    __audit__ = AuditPolicy("notifications.type_setting")

    type_code: Mapped[str] = mapped_column(String(TYPE_CODE_MAX_LENGTH))
    # Off: the organization sends nothing of the type, on any channel.
    enabled: Mapped[bool]
    email_enabled: Mapped[bool]
    push_enabled: Mapped[bool]

    __table_args__ = (
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "type_code"),
    )


class PushDevice(UuidPrimaryKeyMixin, Base):
    __tablename__ = "push_devices"

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(User.id, ondelete="CASCADE"))
    # Push goes only to devices whose session is live, so signing out stops it.
    session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey(AuthSession.id, ondelete="CASCADE"))
    platform: Mapped[str] = mapped_column(String(10))
    # The gateway's token for the installation. Not a credential of the user.
    token: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    last_seen_at: Mapped[datetime] = mapped_column(server_default=func.now())

    __table_args__ = (
        UniqueConstraint("token"),
        Index(None, "user_id"),
        Index(None, "session_id"),
        enum_check("platform", PushPlatform),
        CheckConstraint(f"char_length(token) BETWEEN 1 AND {TOKEN_MAX_LENGTH}", name="token"),
    )
