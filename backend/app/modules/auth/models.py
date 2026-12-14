"""Sign-in sessions, their refresh tokens, and the login history (DATABASE_SCHEMA §4).

A session is one signed-in device. Its refresh tokens form a chain: each use replaces the token
with a new one (`rotated_from_id`). Only SHA-256 hashes of refresh tokens are stored.
"""

import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, ForeignKey, Index, LargeBinary, String, func, text
from sqlalchemy.dialects.postgresql import INET
from sqlalchemy.orm import Mapped, mapped_column

from app.core.security import SessionEndReason
from app.modules.auth.enums import ClientPlatform, LoginEventType
from app.shared.models.base import Base, UuidPrimaryKeyMixin
from app.shared.models.columns import enum_check


class AuthSession(UuidPrimaryKeyMixin, Base):
    __tablename__ = "auth_sessions"

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    # Chosen by the app once per installation, so a user can recognise the device.
    device_id: Mapped[uuid.UUID | None]
    device_name: Mapped[str | None] = mapped_column(String(100))
    platform: Mapped[str | None] = mapped_column(String(20))
    app_version: Mapped[str | None] = mapped_column(String(30))
    ip_address: Mapped[str | None] = mapped_column(INET)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    last_seen_at: Mapped[datetime]
    expires_at: Mapped[datetime]
    # When the user last proved who they are here: sign-in or re-authentication (step-up).
    authenticated_at: Mapped[datetime] = mapped_column(server_default=func.now())
    # Set when sign-in passed a second factor (SECURITY §3.7).
    mfa_verified_at: Mapped[datetime | None]
    revoked_at: Mapped[datetime | None]
    revoked_reason: Mapped[str | None] = mapped_column(String(30))

    __table_args__ = (
        Index(None, "user_id", postgresql_where=text("revoked_at IS NULL")),
        enum_check("platform", ClientPlatform),
        enum_check("revoked_reason", SessionEndReason),
        CheckConstraint(
            "(revoked_at IS NULL) = (revoked_reason IS NULL)", name="revocation_has_reason"
        ),
    )


class RefreshToken(UuidPrimaryKeyMixin, Base):
    __tablename__ = "refresh_tokens"

    session_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("auth_sessions.id", ondelete="CASCADE")
    )
    token_hash: Mapped[bytes] = mapped_column(LargeBinary(32), unique=True)
    rotated_from_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("refresh_tokens.id"))
    issued_at: Mapped[datetime]
    expires_at: Mapped[datetime]
    # Set when the token is exchanged for its successor.
    used_at: Mapped[datetime | None]
    revoked_at: Mapped[datetime | None]

    __table_args__ = (
        Index(None, "session_id"),
        Index(None, "rotated_from_id"),
        CheckConstraint("octet_length(token_hash) = 32", name="token_hash_sha256"),
    )


class _OneTimeToken(UuidPrimaryKeyMixin):
    """A token sent by email: single use, short-lived, stored as a SHA-256 hash (SECURITY §3.3)."""

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    token_hash: Mapped[bytes] = mapped_column(LargeBinary(32), unique=True)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    expires_at: Mapped[datetime]
    used_at: Mapped[datetime | None]


class PasswordResetToken(_OneTimeToken, Base):
    __tablename__ = "password_reset_tokens"

    __table_args__ = (
        Index(None, "user_id"),
        CheckConstraint("octet_length(token_hash) = 32", name="token_hash_sha256"),
    )


class EmailVerificationToken(_OneTimeToken, Base):
    __tablename__ = "email_verification_tokens"

    # The address being verified. Changing the account's email makes the token useless.
    email: Mapped[str] = mapped_column(String(254))

    __table_args__ = (
        Index(None, "user_id"),
        CheckConstraint("octet_length(token_hash) = 32", name="token_hash_sha256"),
    )


class MfaChallenge(_OneTimeToken, Base):
    """The step between a right password and a second-factor code at sign-in (SECURITY §3.2).

    It remembers the device of the sign-in, so the session opens as if in one step.
    """

    __tablename__ = "auth_mfa_challenges"

    device_id: Mapped[uuid.UUID | None]
    device_name: Mapped[str | None] = mapped_column(String(100))
    password_change_required: Mapped[bool]
    attempts: Mapped[int] = mapped_column(server_default=text("0"))

    __table_args__ = (
        Index(None, "user_id"),
        CheckConstraint("octet_length(token_hash) = 32", name="token_hash_sha256"),
        CheckConstraint("attempts BETWEEN 0 AND 5", name="attempts_range"),
    )


class LoginEvent(UuidPrimaryKeyMixin, Base):
    """One sign-in attempt, logout, or token event (SECURITY §3.2). Never updated."""

    __tablename__ = "login_events"

    # Null when the identifier matched no account.
    user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    session_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("auth_sessions.id"))
    # Enough to recognise an identifier, never the whole of it.
    identifier_masked: Mapped[str | None] = mapped_column(String(120))
    event_type: Mapped[str] = mapped_column(String(30))
    failure_reason: Mapped[str | None] = mapped_column(String(30))
    ip_address: Mapped[str | None] = mapped_column(INET)
    user_agent: Mapped[str | None] = mapped_column(String(300))
    device_id: Mapped[uuid.UUID | None]
    occurred_at: Mapped[datetime] = mapped_column(server_default=func.now())

    __table_args__ = (
        Index(None, "user_id", "occurred_at"),
        Index(None, "occurred_at"),
        enum_check("event_type", LoginEventType),
    )
