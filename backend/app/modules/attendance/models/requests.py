"""What somebody asks to have changed or counted (DATABASE_SCHEMA §15, D-104): a correction of a
day, and overtime. Both go through the approval engine, and have its statuses."""

import uuid
from datetime import date, datetime
from typing import Any, Final

from sqlalchemy import (
    CheckConstraint,
    Index,
    SmallInteger,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.approvals.interface import InstanceStatus
from app.modules.attendance.enums import CorrectionOrigin, WorkMode
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import between, enum_check, same_organization
from app.shared.models.tenant import TenantMixin

CORRECTION: Final = "attendance.correction"
OVERTIME: Final = "attendance.overtime_request"
REASON_MAX_LENGTH: Final = 1000
OVERTIME_MINUTES_RANGE: Final = (1, 1440)
# Still to be decided, or waiting for the employee to answer.
OPEN_STATUSES: Final = (InstanceStatus.IN_REVIEW, InstanceStatus.RETURNED)


class AttendanceRequest(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin
):
    """What both have. One day has one open request of a kind."""

    employee_id: Mapped[uuid.UUID]
    work_date: Mapped[date]
    reason: Mapped[str] = mapped_column(String(REASON_MAX_LENGTH))
    status: Mapped[str] = mapped_column(String(20))
    decided_at: Mapped[datetime | None]


def _rules(table: str) -> tuple[Any, ...]:
    waiting = ", ".join(f"'{status.value}'" for status in OPEN_STATUSES)
    return (
        same_organization("employee_id", "employees"),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "number"),
        Index(None, "organization_id", "employee_id", "work_date"),
        Index(
            f"uq_{table}_open",
            "employee_id",
            "work_date",
            unique=True,
            postgresql_where=text(f"status IN ({waiting})"),
        ),
        enum_check("status", InstanceStatus),
    )


class AttendanceCorrection(AttendanceRequest, Base):
    """The stays a day should have. Once approved, or entered by HR, they are the day's."""

    __tablename__ = "attendance_corrections"
    __audit__ = AuditPolicy(CORRECTION)

    origin: Mapped[str] = mapped_column(String(20))
    # Of a request. What HR enters isn't routed, and has none.
    number: Mapped[str | None] = mapped_column(String(60))

    __table_args__ = (
        *_rules("attendance_corrections"),
        enum_check("origin", CorrectionOrigin),
        CheckConstraint(
            f"(number IS NULL) = (origin = '{CorrectionOrigin.ENTRY.value}')",
            name="number_of_a_request",
        ),
    )


class CorrectionStay(TenantMixin, TimestampMixin, Base):
    """None at all: they weren't there that day."""

    __tablename__ = "attendance_correction_stays"
    __audit__ = AuditPolicy("attendance.correction_stay", entity_id="correction_id")

    correction_id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    # From 1, in order of time.
    position: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    check_in_at: Mapped[datetime]
    check_out_at: Mapped[datetime]
    work_mode: Mapped[str] = mapped_column(String(20))
    business_location_id: Mapped[uuid.UUID | None]

    __table_args__ = (
        same_organization("correction_id", "attendance_corrections", ondelete="CASCADE"),
        same_organization("business_location_id", "business_locations"),
        Index(None, "organization_id", "correction_id"),
        CheckConstraint("check_out_at > check_in_at", name="in_order"),
        enum_check("work_mode", WorkMode),
    )


class OvertimeRequest(AttendanceRequest, Base):
    """Asked for before the day or after it. What counts is what was approved, as far as it was
    worked beyond the plan. No rate is kept here: rates are payroll's (D-099)."""

    __tablename__ = "overtime_requests"
    __audit__ = AuditPolicy(OVERTIME)

    number: Mapped[str] = mapped_column(String(60))
    minutes: Mapped[int] = mapped_column(SmallInteger)

    __table_args__ = (*_rules("overtime_requests"), between("minutes", OVERTIME_MINUTES_RANGE))
