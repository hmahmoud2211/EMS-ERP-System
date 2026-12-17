"""Leave that employees ask for, or that HR enters (DATABASE_SCHEMA §15, D-107), and the days it
comes to."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Final

from sqlalchemy import (
    CheckConstraint,
    Index,
    Numeric,
    String,
    UniqueConstraint,
    false,
    text,
)
from sqlalchemy.dialects.postgresql import ExcludeConstraint
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import literal_column

from app.modules.approvals.interface import OPEN_STATUSES, InstanceStatus
from app.modules.attendance.interface import DayPart
from app.modules.leave.enums import LeaveOrigin
from app.modules.leave.models.types import DAYS
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import enum_check, same_organization
from app.shared.models.papers import PapersMixin
from app.shared.models.tenant import TenantMixin

LEAVE_REQUEST: Final = "leave.request"
REASON_MAX_LENGTH: Final = 1000
# Still to be decided, or approved: what keeps its days from being asked for again.
HOLDING_STATUSES: Final = (*OPEN_STATUSES, InstanceStatus.APPROVED)

# The half days of a leave, counted from a day long passed, so that one may end at midday and
# another begin there.
_HALVES: Final = (
    "int4range("
    "(starts_on - DATE '1900-01-01') * 2 + starts_midday::int,"
    " (ends_on - DATE '1900-01-01') * 2 + 2 - ends_midday::int)"
)


class LeaveRequest(
    UuidPrimaryKeyMixin,
    TenantMixin,
    AuthoredMixin,
    TimestampMixin,
    VersionMixin,
    PapersMixin,
    Base,
):
    __tablename__ = "leave_requests"
    # What it is for may be medical: that it changed shows, never what it says.
    __audit__ = AuditPolicy(LEAVE_REQUEST, redacted=frozenset({"reason", "cancel_reason"}))

    number: Mapped[str] = mapped_column(String(60), sort_order=-80)
    origin: Mapped[str] = mapped_column(String(20))
    employee_id: Mapped[uuid.UUID]
    leave_type_id: Mapped[uuid.UUID]
    starts_on: Mapped[date]
    ends_on: Mapped[date]
    # The first day is worked until midday, and the last one from midday on.
    starts_midday: Mapped[bool] = mapped_column(server_default=false())
    ends_midday: Mapped[bool] = mapped_column(server_default=false())
    # What its `LeaveDay`s add up to.
    days: Mapped[Decimal] = mapped_column(DAYS)
    reason: Mapped[str | None] = mapped_column(String(REASON_MAX_LENGTH))
    status: Mapped[str] = mapped_column(String(20))
    decided_at: Mapped[datetime | None]
    # After it was approved, and why if it was HR.
    cancelled_at: Mapped[datetime | None]
    cancel_reason: Mapped[str | None] = mapped_column(String(REASON_MAX_LENGTH))

    __table_args__ = (
        same_organization("employee_id", "employees"),
        same_organization("leave_type_id", "leave_types"),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "number"),
        # Nobody is on two leaves at once. Full name: the convention has no rule for these.
        ExcludeConstraint(
            (literal_column("employee_id"), "="),
            (literal_column(_HALVES), "&&"),
            using="gist",
            where=text(f"status IN ({', '.join(f"'{each.value}'" for each in HOLDING_STATUSES)})"),
            name="ex_leave_requests_no_overlap",
        ),
        Index(None, "organization_id", "employee_id", "starts_on"),
        Index(None, "organization_id", "leave_type_id"),
        Index(None, "organization_id", "starts_on", "ends_on"),
        enum_check("origin", LeaveOrigin),
        enum_check("status", InstanceStatus),
        CheckConstraint("ends_on >= starts_on", name="in_order"),
        CheckConstraint(
            "ends_on > starts_on OR NOT (starts_midday AND ends_midday)", name="not_empty"
        ),
        # None, once every one of its days has become a day off or a holiday.
        CheckConstraint("days >= 0", name="days_not_negative"),
    )


class LeaveDay(TenantMixin, TimestampMixin, Base):
    """A day of a leave that counts, as the employee's schedule was when it was asked for, approved,
    or counted again. A day off within it has no row, unless the type counts every day."""

    __tablename__ = "leave_days"

    leave_request_id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    leave_date: Mapped[date] = mapped_column(primary_key=True)
    part: Mapped[str] = mapped_column(String(20))
    days: Mapped[Decimal] = mapped_column(Numeric(2, 1))

    __table_args__ = (
        same_organization("leave_request_id", "leave_requests", ondelete="CASCADE"),
        Index(None, "organization_id", "leave_request_id"),
        enum_check("part", DayPart),
        CheckConstraint("days IN (0.5, 1)", name="half_or_whole"),
    )
