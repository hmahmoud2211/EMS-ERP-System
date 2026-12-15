"""User accounts, their password history, and their second factors (DATABASE_SCHEMA §4).

Users are global: one account can work in several organizations of the group (SECURITY §3.1).
Email addresses are stored lower-case and are unique.
"""

import uuid
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    ForeignKey,
    Index,
    LargeBinary,
    String,
    UniqueConstraint,
    false,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.users.enums import Locale, MfaFactorType, ThemePreference, UserStatus, UserType
from app.shared.models.audit import ACCOUNT_ENTITY
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import enum_check


class User(UuidPrimaryKeyMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base):
    __tablename__ = "users"
    # Accounts are group-wide, so their changes are in the deployment chain. Sign-in bookkeeping
    # is left out: the login history and the security events record it.
    __audit__ = AuditPolicy(
        ACCOUNT_ENTITY,
        organization=None,
        ignored=frozenset(
            {"failed_login_count", "last_failed_login_at", "locked_until", "last_login_at"}
        ),
    )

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
    # Null until the user chooses; the app then keeps its own choice (D-083).
    theme_preference: Mapped[str | None] = mapped_column(String(10))
    suspended_reason: Mapped[str | None] = mapped_column(String(500))
    # Lockout state (SECURITY §3.9): consecutive failures and a temporary lock.
    failed_login_count: Mapped[int] = mapped_column(server_default=text("0"))
    last_failed_login_at: Mapped[datetime | None]
    locked_until: Mapped[datetime | None]
    last_login_at: Mapped[datetime | None]
    # True while a confirmed TOTP factor exists: sign-in then asks for a code (SECURITY §3.7).
    mfa_enabled: Mapped[bool] = mapped_column(server_default=false())
    status: Mapped[str] = mapped_column(
        String(20), server_default=UserStatus.ACTIVE.value, sort_order=90
    )

    __table_args__ = (
        Index("uq_users_email", func.lower(text("email")), unique=True),
        CheckConstraint("email = lower(email)", name="email_lower_case"),
        CheckConstraint("failed_login_count >= 0", name="failed_login_count_not_negative"),
        enum_check("user_type", UserType),
        enum_check("preferred_locale", Locale),
        enum_check("theme_preference", ThemePreference),
        enum_check("status", UserStatus),
    )


class PasswordHistory(UuidPrimaryKeyMixin, Base):
    """A user's latest password hashes, the current one included, so none is reused soon."""

    __tablename__ = "password_history"

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

    __table_args__ = (Index(None, "user_id", "created_at"),)


class MfaFactor(UuidPrimaryKeyMixin, Base):
    """A second factor. Only TOTP for now; one per user, pending until its first code."""

    __tablename__ = "mfa_factors"

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    factor_type: Mapped[str] = mapped_column(String(20))
    # Sealed with the data-encryption key and bound to the user (SECURITY §8, D-069).
    secret_encrypted: Mapped[bytes] = mapped_column(LargeBinary)
    # The last time step whose code was accepted: no code of that step or before works again.
    last_used_step: Mapped[int | None] = mapped_column(BigInteger)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    confirmed_at: Mapped[datetime | None]

    __table_args__ = (
        UniqueConstraint("user_id", "factor_type"),
        enum_check("factor_type", MfaFactorType),
    )


class MfaRecoveryCode(UuidPrimaryKeyMixin, Base):
    """A single-use recovery code, stored as a SHA-256 hash."""

    __tablename__ = "mfa_recovery_codes"

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    code_hash: Mapped[bytes] = mapped_column(LargeBinary(32))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    used_at: Mapped[datetime | None]

    __table_args__ = (
        UniqueConstraint("user_id", "code_hash"),
        CheckConstraint("octet_length(code_hash) = 32", name="code_hash_sha256"),
    )
