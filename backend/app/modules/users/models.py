"""User accounts and their password history (DATABASE_SCHEMA §4).

Users are global: one account can work in several organizations of the group (SECURITY §3.1).
Email addresses are stored lower-case and are unique.
"""

import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, ForeignKey, Index, String, false, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.users.enums import Locale, UserStatus, UserType
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import enum_check


class User(UuidPrimaryKeyMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base):
    __tablename__ = "users"

    email: Mapped[str] = mapped_column(String(254), sort_order=-80)
    # Set when the user proves they read this address; cleared when the address changes.
    email_verified_at: Mapped[datetime | None]
    display_name: Mapped[str] = mapped_column(String(200))
    phone: Mapped[str | None] = mapped_column(String(30))
    user_type: Mapped[str] = mapped_column(String(30), server_default=UserType.INTERNAL.value)
    # Argon2id. Null until a password is set, for example by an invitation (P1-10).
    password_hash: Mapped[str | None] = mapped_column(String(255))
    password_changed_at: Mapped[datetime | None]
    must_change_password: Mapped[bool] = mapped_column(server_default=false())
    preferred_locale: Mapped[str | None] = mapped_column(String(2))
    timezone: Mapped[str | None] = mapped_column(String(64))
    suspended_reason: Mapped[str | None] = mapped_column(String(500))
    # Lockout state (SECURITY §3.9): consecutive failures and a temporary lock.
    failed_login_count: Mapped[int] = mapped_column(server_default=text("0"))
    last_failed_login_at: Mapped[datetime | None]
    locked_until: Mapped[datetime | None]
    last_login_at: Mapped[datetime | None]
    status: Mapped[str] = mapped_column(
        String(20), server_default=UserStatus.ACTIVE.value, sort_order=90
    )

    __table_args__ = (
        Index("uq_users_email", func.lower(text("email")), unique=True),
        CheckConstraint("email = lower(email)", name="email_lower_case"),
        CheckConstraint("failed_login_count >= 0", name="failed_login_count_not_negative"),
        enum_check("user_type", UserType),
        enum_check("preferred_locale", Locale),
        enum_check("status", UserStatus),
    )


class PasswordHistory(UuidPrimaryKeyMixin, Base):
    """A user's latest password hashes, the current one included, so none is reused soon."""

    __tablename__ = "password_history"

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

    __table_args__ = (Index(None, "user_id", "created_at"),)
