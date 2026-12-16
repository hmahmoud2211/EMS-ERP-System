"""Employment types and contracts (DATABASE_SCHEMA §15, D-100).

A contract is effective-dated, and an employee's contracts never overlap, so on any day there is
at most one: the employee's type of employment is that one's. A contract holds no salary (D-099).
"""

import uuid
from datetime import date
from typing import Final

from sqlalchemy import (
    CheckConstraint,
    ColumnElement,
    Index,
    String,
    UniqueConstraint,
    false,
)
from sqlalchemy.dialects.postgresql import ExcludeConstraint
from sqlalchemy.ext.hybrid import hybrid_property
from sqlalchemy.orm import Mapped, foreign, mapped_column, relationship
from sqlalchemy.sql import func, literal_column

from app.modules.employees.models.papers import PapersMixin
from app.modules.employees.models.reminders import REMIND_DAYS_RANGE, RemindersMixin
from app.modules.organizations.interface import RecordStatus
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import any_present, between, enum_check, same_organization
from app.shared.models.tenant import TenantMixin

NOTICE_DAYS_RANGE: Final = (0, 365)


def earliest(*days: date | None) -> date | None:
    """The first of the days there are, as LEAST does in PostgreSQL."""
    return min((day for day in days if day is not None), default=None)


class EmploymentType(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    """The organization's own list, such as permanent, fixed-term, or intern (Rule §4)."""

    __tablename__ = "employment_types"
    __audit__ = AuditPolicy("employees.employment_type")

    code: Mapped[str] = mapped_column(String(20), sort_order=-80)
    name_en: Mapped[str | None] = mapped_column(String(200))
    name_ar: Mapped[str | None] = mapped_column(String(200))
    # A contract of this type names the day it ends.
    requires_end_date: Mapped[bool] = mapped_column(server_default=false())
    status: Mapped[str] = mapped_column(
        String(20), server_default=RecordStatus.ACTIVE.value, sort_order=90
    )

    __table_args__ = (
        UniqueConstraint("organization_id", "code"),
        UniqueConstraint("organization_id", "id"),
        any_present("name_present", "name_en", "name_ar"),
        enum_check("status", RecordStatus),
    )


def _no_overlap() -> ExcludeConstraint:
    """Named in full: the naming convention has no rule for these. LEAST ignores nulls, and a
    range without an end goes on for good."""
    last_day = func.least(literal_column("ends_on"), literal_column("ended_on"))
    days = func.daterange(literal_column("starts_on"), last_day, literal_column("'[]'"))
    return ExcludeConstraint(
        (literal_column("employee_id"), "="),
        (days, "&&"),
        using="gist",
        name="ex_employment_contracts_no_overlap",
    )


class EmploymentContract(
    UuidPrimaryKeyMixin,
    TenantMixin,
    PapersMixin,
    RemindersMixin,
    AuthoredMixin,
    TimestampMixin,
    VersionMixin,
    Base,
):
    __tablename__ = "employment_contracts"
    # The job's own bookkeeping isn't a change of the contract.
    __audit__ = AuditPolicy(
        "employees.contract", ignored=frozenset({"end_reminded_for", "probation_reminded_for"})
    )

    employee_id: Mapped[uuid.UUID]
    employment_type_id: Mapped[uuid.UUID]
    # The number on the paper, if it has one.
    reference: Mapped[str | None] = mapped_column(String(50))
    starts_on: Mapped[date]
    # The last day as agreed. Null: open-ended.
    ends_on: Mapped[date | None]
    # The last day it was in force, where it ended before that.
    ended_on: Mapped[date | None]
    probation_ends_on: Mapped[date | None]
    notice_days: Mapped[int | None]
    # The agreed end and the end of the probation that were last reminded of.
    end_reminded_for: Mapped[date | None]
    probation_reminded_for: Mapped[date | None]

    employment_type: Mapped[EmploymentType] = relationship(
        primaryjoin=lambda: EmploymentType.id == foreign(EmploymentContract.employment_type_id),
        viewonly=True,
        lazy="raise",
    )

    @hybrid_property
    def last_day(self) -> date | None:
        """The last day it is, or was, in force. None while it has no end."""
        return earliest(self.ends_on, self.ended_on)

    @last_day.inplace.expression
    @classmethod
    def _last_day_expression(cls) -> ColumnElement[date | None]:
        return func.least(cls.ends_on, cls.ended_on)

    __table_args__ = (
        same_organization("employee_id", "employees"),
        same_organization("employment_type_id", "employment_types"),
        _no_overlap(),
        UniqueConstraint("organization_id", "id"),
        Index(None, "organization_id", "employee_id"),
        Index(None, "organization_id", "employment_type_id"),
        CheckConstraint("ends_on >= starts_on", name="ends_after_start"),
        CheckConstraint("ended_on >= starts_on", name="ended_after_start"),
        CheckConstraint("ended_on <= ends_on", name="ended_by_agreed_end"),
        CheckConstraint("probation_ends_on >= starts_on", name="probation_after_start"),
        CheckConstraint("probation_ends_on <= ends_on", name="probation_by_agreed_end"),
        between("notice_days", NOTICE_DAYS_RANGE),
        between("remind_days_before", REMIND_DAYS_RANGE),
    )
