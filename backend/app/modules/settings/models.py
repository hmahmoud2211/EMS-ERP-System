"""Flags, module switches, policies, branding, and document sequences (DATABASE_SCHEMA §7).

- `feature_flags` holds the choices that differ from a flag's default: the deployment's (no
  organization) and each organization's. The flags themselves, with their defaults, are declared in
  code by the modules.
- `module_settings` holds an organization's choice to switch a module off, or on again.
- `password_policies` holds an organization's own security policy, when it has one.
- `organization_brandings` holds an organization's brand colours.
- `document_sequences` holds an organization's own number format for a document type, and
  `document_sequence_counters` the last number issued in each period (D-088).

Every change is in the audit trail, except the counters' increments: the documents they number are
audited themselves.
"""

import uuid

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    ForeignKey,
    SmallInteger,
    String,
    UniqueConstraint,
    false,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.organizations.interface import Organization
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin
from app.shared.models.columns import enum_check
from app.shared.models.tenant import TenantMixin
from app.shared.services.account_policy import (
    HISTORY_RANGE,
    LOCKOUT_MINUTES_RANGE,
    LOCKOUT_THRESHOLD_RANGE,
    MAX_AGE_DAYS_RANGE,
    MIN_LENGTH_RANGE,
)
from app.shared.services.numbering import (
    CODE_PATTERN,
    PADDING_RANGE,
    PREFIX_MAX_LENGTH,
    PREFIX_PATTERN,
    SERIES_MAX_LENGTH,
    SERIES_PATTERN,
    ResetPolicy,
)

__all__ = [
    "DocumentSequence",
    "DocumentSequenceCounter",
    "FeatureFlag",
    "ModuleSetting",
    "Organization",
    "OrganizationBranding",
    "PasswordPolicy",
]

FLAG_KEY_PATTERN = r"^[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*$"
COLOR_PATTERN = r"^#[0-9A-F]{6}$"


def _within(column: str, bounds: tuple[int, int]) -> CheckConstraint:
    low, high = bounds
    return CheckConstraint(f"{column} BETWEEN {low} AND {high}", name=f"{column}_range")


class FeatureFlag(UuidPrimaryKeyMixin, AuthoredMixin, TimestampMixin, Base):
    __tablename__ = "feature_flags"
    # A deployment-wide choice has no organization, so it is in the deployment chain.
    __audit__ = AuditPolicy("settings.feature_flag")

    # Null: the deployment's choice, which each organization may override.
    organization_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey(Organization.id), sort_order=-90
    )
    key: Mapped[str] = mapped_column(String(100))
    enabled: Mapped[bool]

    __table_args__ = (
        UniqueConstraint("organization_id", "key", postgresql_nulls_not_distinct=True),
        CheckConstraint(f"key ~ '{FLAG_KEY_PATTERN}'", name="key_format"),
    )


class ModuleSetting(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, Base):
    __tablename__ = "module_settings"
    __audit__ = AuditPolicy("settings.module_setting")

    module_id: Mapped[str] = mapped_column(String(50))
    enabled: Mapped[bool]

    __table_args__ = (
        UniqueConstraint("organization_id", "module_id"),
        # The composite foreign-key target every tenant table has (D-054).
        UniqueConstraint("organization_id", "id"),
    )


class PasswordPolicy(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, Base):
    __tablename__ = "password_policies"
    __audit__ = AuditPolicy("settings.password_policy")

    min_length: Mapped[int]
    require_upper: Mapped[bool] = mapped_column(server_default=false())
    require_lower: Mapped[bool] = mapped_column(server_default=false())
    require_digit: Mapped[bool] = mapped_column(server_default=false())
    require_symbol: Mapped[bool] = mapped_column(server_default=false())
    # Null: passwords never expire.
    max_age_days: Mapped[int | None]
    history_count: Mapped[int]
    lockout_threshold: Mapped[int]
    lockout_minutes: Mapped[int]
    # Everyone acting in the organization must use MFA.
    mfa_required: Mapped[bool] = mapped_column(server_default=false())

    __table_args__ = (
        UniqueConstraint("organization_id"),
        UniqueConstraint("organization_id", "id"),
        _within("min_length", MIN_LENGTH_RANGE),
        _within("history_count", HISTORY_RANGE),
        _within("lockout_threshold", LOCKOUT_THRESHOLD_RANGE),
        _within("lockout_minutes", LOCKOUT_MINUTES_RANGE),
        _within("max_age_days", MAX_AGE_DAYS_RANGE),
    )


class OrganizationBranding(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, Base):
    __tablename__ = "organization_brandings"
    __audit__ = AuditPolicy("settings.branding")

    # `#RRGGBB` in upper case; null keeps the app's default (DESIGN_SYSTEM §6).
    primary_color: Mapped[str | None] = mapped_column(String(7))
    secondary_color: Mapped[str | None] = mapped_column(String(7))

    __table_args__ = (
        UniqueConstraint("organization_id"),
        UniqueConstraint("organization_id", "id"),
        CheckConstraint(f"primary_color ~ '{COLOR_PATTERN}'", name="primary_color_format"),
        CheckConstraint(f"secondary_color ~ '{COLOR_PATTERN}'", name="secondary_color_format"),
    )


class DocumentSequence(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, Base):
    """An organization's own number format for a document type, in place of the type's default."""

    __tablename__ = "document_sequences"
    __audit__ = AuditPolicy("settings.document_sequence")

    # A type a module declares in code (`registry.numbering`).
    document_type: Mapped[str] = mapped_column(String(100))
    prefix: Mapped[str] = mapped_column(String(PREFIX_MAX_LENGTH))
    padding: Mapped[int] = mapped_column(SmallInteger)
    reset_policy: Mapped[str] = mapped_column(String(20))

    __table_args__ = (
        UniqueConstraint("organization_id", "document_type"),
        UniqueConstraint("organization_id", "id"),
        CheckConstraint(f"document_type ~ '{CODE_PATTERN}'", name="document_type_format"),
        CheckConstraint(f"prefix ~ '{PREFIX_PATTERN}'", name="prefix_format"),
        _within("padding", PADDING_RANGE),
        enum_check("reset_policy", ResetPolicy),
    )


class DocumentSequenceCounter(UuidPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    """The last number issued for a document type in one period (`all`, `2026`, or `FY2026`), for
    each of its series if it has them.

    Allocation increments it in the document's own transaction, so the row stays locked until that
    commits, and a rollback gives the number back (D-088). It exists whether or not the
    organization has its own format.
    """

    __tablename__ = "document_sequence_counters"
    # Only an administrator's change of the next number is captured: allocation is one statement
    # that bypasses the unit of work.
    __audit__ = AuditPolicy("settings.document_sequence_counter")

    document_type: Mapped[str] = mapped_column(String(100))
    # Such as a journal's code. Empty for a type without series.
    series: Mapped[str] = mapped_column(String(SERIES_MAX_LENGTH), server_default="")
    period: Mapped[str] = mapped_column(String(10))
    last_value: Mapped[int] = mapped_column(BigInteger)

    __table_args__ = (
        UniqueConstraint("organization_id", "document_type", "series", "period"),
        UniqueConstraint("organization_id", "id"),
        CheckConstraint(f"document_type ~ '{CODE_PATTERN}'", name="document_type_format"),
        CheckConstraint(f"series ~ '{SERIES_PATTERN}'", name="series_format"),
        CheckConstraint("period ~ '^(all|[0-9]{4}|FY[0-9]{4})$'", name="period_format"),
        CheckConstraint("last_value >= 0", name="last_value_not_negative"),
    )
