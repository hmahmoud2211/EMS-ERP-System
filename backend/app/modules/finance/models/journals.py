"""Journals, exchange rates, and the organization's finance settings (DATABASE_SCHEMA §14)."""

from datetime import date
from decimal import Decimal

from sqlalchemy import (
    CHAR,
    CheckConstraint,
    ForeignKey,
    Index,
    Numeric,
    String,
    UniqueConstraint,
    false,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.organizations.interface import RecordStatus
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import any_present, enum_check
from app.shared.models.tenant import TenantMixin
from app.shared.services.postings import JournalType

MONEY = Numeric(19, 4)
RATE = Numeric(18, 8)


class Journal(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base):
    """A book of entries with its own numbers: its code is their series (I-10). Postings of other
    modules go to the default journal of their type."""

    __tablename__ = "journals"
    __audit__ = AuditPolicy("finance.journal")

    code: Mapped[str] = mapped_column(String(20))
    name_en: Mapped[str | None] = mapped_column(String(200))
    name_ar: Mapped[str | None] = mapped_column(String(200))
    journal_type: Mapped[str] = mapped_column(String(20))
    is_default: Mapped[bool] = mapped_column(server_default=false())
    status: Mapped[str] = mapped_column(String(20), server_default=RecordStatus.ACTIVE.value)

    __table_args__ = (
        UniqueConstraint("organization_id", "code"),
        UniqueConstraint("organization_id", "id"),
        Index(
            "uq_journals_default",
            "organization_id",
            "journal_type",
            unique=True,
            postgresql_where=text("is_default"),
        ),
        any_present("name_present", "name_en", "name_ar"),
        enum_check("journal_type", JournalType),
        enum_check("status", RecordStatus),
        CheckConstraint("NOT is_default OR status = 'active'", name="default_is_active"),
    )


class ExchangeRate(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    """What one unit of a currency is worth in the organization's base currency, on one day.

    An entry's lines keep the rate they were posted at, so changing one changes no posted entry.
    """

    __tablename__ = "exchange_rates"
    __audit__ = AuditPolicy("finance.exchange_rate")

    currency_code: Mapped[str] = mapped_column(CHAR(3), ForeignKey("currencies.code"))
    rate_date: Mapped[date]
    rate: Mapped[Decimal] = mapped_column(RATE)

    __table_args__ = (
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "currency_code", "rate_date"),
        CheckConstraint("rate > 0", name="rate_positive"),
    )


class FinanceSettings(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, Base):
    """One row per organization, once it has chosen anything."""

    __tablename__ = "finance_settings"
    __audit__ = AuditPolicy("finance.settings")

    # In the base currency. Above it, whoever prepared an entry can't post it (SoD-02). Null: they
    # never can.
    dual_control_threshold: Mapped[Decimal | None] = mapped_column(MONEY)

    __table_args__ = (
        UniqueConstraint("organization_id"),
        UniqueConstraint("organization_id", "id"),
        CheckConstraint("dual_control_threshold >= 0", name="threshold_not_negative"),
    )
