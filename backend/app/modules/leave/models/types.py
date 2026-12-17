"""Leave types and the policies that govern them (DATABASE_SCHEMA §15, D-107).

The organization enters its own. Nothing statutory is built in: no number of days, no waiting
period, and no carryover is suggested (D-099).
"""

import uuid
from datetime import date
from decimal import Decimal
from typing import Final

from sqlalchemy import (
    CheckConstraint,
    Index,
    Numeric,
    SmallInteger,
    String,
    UniqueConstraint,
    false,
    text,
    true,
)
from sqlalchemy.dialects.postgresql import ExcludeConstraint
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func, literal_column

from app.modules.leave.enums import DayCount, LeaveAccrual
from app.modules.organizations.interface import RecordStatus
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import any_present, between, enum_check, same_organization
from app.shared.models.tenant import TenantMixin

# To the hundredth: a twelfth of a year's days rarely is a whole half.
DAYS: Final = Numeric(6, 2)
MAX_DAYS: Final = Decimal(366)
DAYS_RANGE: Final = (0, 366)
MONTHS_RANGE: Final = (0, 600)
# A year ends what it carried, so nothing carried lasts for longer.
CARRYOVER_MONTHS_RANGE: Final = (1, 11)
_ZERO: Final = text("0")


class LeaveType(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    __tablename__ = "leave_types"
    __audit__ = AuditPolicy("leave.type")

    code: Mapped[str] = mapped_column(String(20), sort_order=-80)
    name_en: Mapped[str | None] = mapped_column(String(200))
    name_ar: Mapped[str | None] = mapped_column(String(200))
    # For payroll, which decides what it means.
    is_paid: Mapped[bool] = mapped_column(server_default=true())
    # Days are given, and leave is taken off them. Otherwise only the policy's limits apply. It
    # never changes: what was taken before would be missing from the ledger.
    has_balance: Mapped[bool] = mapped_column(server_default=true())
    # A type with a balance, whose balance every leave of this one is taken off as well, such as
    # emergency leave that counts against annual leave.
    also_deducts_from_id: Mapped[uuid.UUID | None]
    day_count: Mapped[str] = mapped_column(String(20), server_default=DayCount.WORKING_DAYS.value)
    allows_half_days: Mapped[bool] = mapped_column(server_default=false())
    status: Mapped[str] = mapped_column(
        String(20), server_default=RecordStatus.ACTIVE.value, sort_order=90
    )

    __table_args__ = (
        same_organization("also_deducts_from_id", "leave_types"),
        UniqueConstraint("organization_id", "code"),
        UniqueConstraint("organization_id", "id"),
        Index(None, "organization_id", "also_deducts_from_id"),
        any_present("name_present", "name_en", "name_ar"),
        enum_check("day_count", DayCount),
        enum_check("status", RecordStatus),
        CheckConstraint("also_deducts_from_id <> id", name="deducts_from_another"),
    )


class LeavePolicy(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    """The rules of a type from one day to another, for a branch or for the whole organization. A
    branch's own come first."""

    __tablename__ = "leave_policies"
    __audit__ = AuditPolicy("leave.policy")

    leave_type_id: Mapped[uuid.UUID]
    branch_id: Mapped[uuid.UUID | None]
    starts_on: Mapped[date]
    # The last day. Null: for good.
    ends_on: Mapped[date | None]

    # Of a type with a balance, and null for any other. How many days: its `LeavePolicyStep`s.
    accrual: Mapped[str | None] = mapped_column(String(20))
    # What the next leave year begins with at most. Null: all that is left.
    carryover_max_days: Mapped[Decimal | None] = mapped_column(DAYS)
    # How many months into it what was carried can be used. Null: all of it.
    carryover_expires_after_months: Mapped[int | None] = mapped_column(SmallInteger)

    # How many days ahead it is asked for, or how many days after it began it may still be.
    notice_days: Mapped[int] = mapped_column(SmallInteger, server_default=_ZERO)
    backdated_days: Mapped[int] = mapped_column(SmallInteger, server_default=_ZERO)
    # Of one leave. Null: no limit of its own.
    max_days_per_request: Mapped[Decimal | None] = mapped_column(DAYS)
    # Only whoever has worked for this many months may take it.
    available_after_months: Mapped[int] = mapped_column(SmallInteger, server_default=_ZERO)
    # Leave of more days than this needs a document. Null: none does.
    document_after_days: Mapped[int | None] = mapped_column(SmallInteger)

    __table_args__ = (
        same_organization("leave_type_id", "leave_types"),
        same_organization("branch_id", "branches"),
        # Full name: the naming convention has no rule for these. Without a branch, the
        # organization's own id stands for it.
        ExcludeConstraint(
            (literal_column("leave_type_id"), "="),
            (func.coalesce(literal_column("branch_id"), literal_column("organization_id")), "="),
            (
                func.daterange(
                    literal_column("starts_on"), literal_column("ends_on"), literal_column("'[]'")
                ),
                "&&",
            ),
            using="gist",
            name="ex_leave_policies_no_overlap",
        ),
        UniqueConstraint("organization_id", "id"),
        Index(None, "organization_id", "leave_type_id"),
        Index(None, "organization_id", "branch_id"),
        enum_check("accrual", LeaveAccrual),
        between("carryover_max_days", DAYS_RANGE),
        between("carryover_expires_after_months", CARRYOVER_MONTHS_RANGE),
        between("notice_days", DAYS_RANGE),
        # Fewer than a leave year, so whatever it changes is still counted (`account`).
        between("backdated_days", (0, 365)),
        between("available_after_months", MONTHS_RANGE),
        between("document_after_days", DAYS_RANGE),
        CheckConstraint("max_days_per_request > 0", name="max_days_per_request_positive"),
        CheckConstraint("ends_on >= starts_on", name="in_order"),
        CheckConstraint("least(notice_days, backdated_days) = 0", name="notice_or_backdated"),
        CheckConstraint(
            "accrual IS NOT NULL"
            " OR num_nonnulls(carryover_max_days, carryover_expires_after_months) = 0",
            name="carryover_of_a_balance",
        ),
    )


class LeavePolicyStep(TenantMixin, TimestampMixin, Base):
    """How many days a year somebody has from so many months of service on. The first is from 0."""

    __tablename__ = "leave_policy_steps"
    __audit__ = AuditPolicy("leave.policy_step", entity_id="leave_policy_id")

    leave_policy_id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    after_months: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    days: Mapped[Decimal] = mapped_column(DAYS)

    __table_args__ = (
        same_organization("leave_policy_id", "leave_policies", ondelete="CASCADE"),
        Index(None, "organization_id", "leave_policy_id"),
        between("after_months", MONTHS_RANGE),
        between("days", DAYS_RANGE),
    )
