"""Fiscal years and their accounting periods (DATABASE_SCHEMA §14, D-095).

Nothing in an organization's years or periods overlaps, so a date falls in one period at most.
"""

import uuid
from datetime import date, datetime
from typing import Final

from sqlalchemy import CheckConstraint, ForeignKey, Index, SmallInteger, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import ExcludeConstraint
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func, literal_column

from app.modules.finance.enums import PeriodStatus
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import between, enum_check, same_organization
from app.shared.models.tenant import TenantMixin

PERIODS_PER_YEAR: Final = 12


def _no_overlap(table: str) -> ExcludeConstraint:
    """Named in full: the naming convention has no rule for these."""
    days = func.daterange(
        literal_column("start_date"), literal_column("end_date"), literal_column("'[]'")
    )
    return ExcludeConstraint(
        (literal_column("organization_id"), "="),
        (days, "&&"),
        using="gist",
        name=f"ex_{table}_no_overlap",
    )


class FiscalYear(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, Base):
    """Twelve months, named after the year they start in, as `{FY}` is in document numbers."""

    __tablename__ = "fiscal_years"
    __audit__ = AuditPolicy("finance.fiscal_year")

    name: Mapped[str] = mapped_column(String(20))
    start_date: Mapped[date]
    end_date: Mapped[date]

    __table_args__ = (
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "name"),
        CheckConstraint("end_date > start_date", name="dates_in_order"),
        _no_overlap("fiscal_years"),
    )


class AccountingPeriod(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    """A month of the fiscal year. Entries are posted into it only while it is open (I-5)."""

    __tablename__ = "accounting_periods"
    __audit__ = AuditPolicy("finance.accounting_period")

    fiscal_year_id: Mapped[uuid.UUID]
    period_no: Mapped[int] = mapped_column(SmallInteger)
    start_date: Mapped[date]
    end_date: Mapped[date]
    status: Mapped[str] = mapped_column(String(20), server_default=PeriodStatus.OPEN.value)
    locked_at: Mapped[datetime | None]
    locked_by_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))

    __table_args__ = (
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("fiscal_year_id", "period_no"),
        same_organization("fiscal_year_id", "fiscal_years", ondelete="CASCADE"),
        Index(None, "organization_id", "fiscal_year_id"),
        between("period_no", (1, PERIODS_PER_YEAR)),
        enum_check("status", PeriodStatus),
        CheckConstraint("end_date >= start_date", name="dates_in_order"),
        CheckConstraint("status = 'open' OR locked_at IS NOT NULL", name="lock_recorded"),
        _no_overlap("accounting_periods"),
    )
