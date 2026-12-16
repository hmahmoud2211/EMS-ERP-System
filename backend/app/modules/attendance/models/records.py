"""What somebody worked on each day, beside what they were to work (DATABASE_SCHEMA §15, D-104).

A record is one employee's day. It keeps the plan as it was when the day was recorded, so a shift
changed later changes nothing that has passed. Its stays run from a check-in to its check-out, as
many as there were. A correction never edits one: it replaces the day's stays with its own, and
the ones before are kept.
"""

import uuid
from datetime import date, datetime
from typing import Final

from sqlalchemy import (
    CheckConstraint,
    Index,
    Integer,
    SmallInteger,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import ExcludeConstraint
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func, literal_column

from app.modules.attendance.enums import (
    AttendanceStatus,
    CheckMethod,
    DayPart,
    PlaceResult,
    PlanSource,
    WorkMode,
)
from app.modules.calendar.interface import DayKind
from app.shared.models.audited import AuditPolicy
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import enum_check, same_organization
from app.shared.models.tenant import TenantMixin

_COUNTS: Final = (
    "planned_minutes",
    "planned_break_minutes",
    "worked_minutes",
    "late_minutes",
    "early_leave_minutes",
    "extra_minutes",
)
_NONE: Final = text("0")


class AttendanceRecord(UuidPrimaryKeyMixin, TenantMixin, TimestampMixin, VersionMixin, Base):
    __tablename__ = "attendance_records"
    __audit__ = AuditPolicy("attendance.record")

    employee_id: Mapped[uuid.UUID]
    # The day the shift begins on, or the local date of a day without one.
    work_date: Mapped[date]

    # What they were to work, as `plan` said then. A null kind: nothing said.
    timezone: Mapped[str] = mapped_column(String(64))
    day_kind: Mapped[str | None] = mapped_column(String(20))
    plan_source: Mapped[str | None] = mapped_column(String(20))
    shift_id: Mapped[uuid.UUID | None]
    planned_starts_at: Mapped[datetime | None]
    planned_ends_at: Mapped[datetime | None]
    planned_break_minutes: Mapped[int] = mapped_column(SmallInteger, server_default=_NONE)
    # Without the break, and half of it on half a holiday or half a day off.
    planned_minutes: Mapped[int] = mapped_column(Integer, server_default=_NONE)
    planned_work_mode: Mapped[str | None] = mapped_column(String(20))
    planned_location_id: Mapped[uuid.UUID | None]
    # What they were excused from (`TimeOff`).
    time_off: Mapped[str | None] = mapped_column(String(20))

    # What came of it (`assessment`).
    status: Mapped[str] = mapped_column(String(20))
    worked_minutes: Mapped[int] = mapped_column(Integer, server_default=_NONE)
    late_minutes: Mapped[int] = mapped_column(Integer, server_default=_NONE)
    early_leave_minutes: Mapped[int] = mapped_column(Integer, server_default=_NONE)
    # Worked beyond what was planned. It counts as overtime once a request for it is approved.
    extra_minutes: Mapped[int] = mapped_column(Integer, server_default=_NONE)
    # Until when somebody may still check out, and when the day was closed.
    closes_at: Mapped[datetime]
    closed_at: Mapped[datetime | None]

    __table_args__ = (
        same_organization("employee_id", "employees"),
        same_organization("shift_id", "shifts"),
        same_organization("planned_location_id", "business_locations"),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "employee_id", "work_date"),
        Index(None, "organization_id", "work_date"),
        Index(None, "organization_id", "shift_id"),
        Index(
            "ix_attendance_records_to_close",
            "closes_at",
            postgresql_where=text("closed_at IS NULL"),
        ),
        enum_check("status", AttendanceStatus),
        enum_check("day_kind", DayKind),
        enum_check("plan_source", PlanSource),
        enum_check("planned_work_mode", WorkMode),
        enum_check("time_off", DayPart),
        CheckConstraint(
            "(planned_starts_at IS NULL) = (planned_ends_at IS NULL)"
            " AND planned_ends_at > planned_starts_at",
            name="planned_hours",
        ),
        CheckConstraint(f"least({', '.join(_COUNTS)}) >= 0", name="counts_not_negative"),
    )


class Stay(UuidPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    """From a check-in to its check-out. `*_received_at` is when the server heard of it: later than
    the time itself when the phone was offline."""

    __tablename__ = "attendance_stays"
    __audit__ = AuditPolicy("attendance.stay")

    attendance_record_id: Mapped[uuid.UUID]
    employee_id: Mapped[uuid.UUID]
    check_in_at: Mapped[datetime]
    check_out_at: Mapped[datetime | None]
    check_in_received_at: Mapped[datetime]
    check_out_received_at: Mapped[datetime | None]
    check_in_method: Mapped[str] = mapped_column(String(20))
    check_out_method: Mapped[str | None] = mapped_column(String(20))
    work_mode: Mapped[str] = mapped_column(String(20))
    # Where they say they are, or, with the location check on, where they were found to be.
    business_location_id: Mapped[uuid.UUID | None]
    # Null while the location check is off, and for remote work.
    check_in_place: Mapped[str | None] = mapped_column(String(20))
    check_out_place: Mapped[str | None] = mapped_column(String(20))
    # To the nearest location, when they were outside all of them.
    check_in_distance_meters: Mapped[int | None]
    check_out_distance_meters: Mapped[int | None]
    # The correction it comes from, and the one that replaced it. A replaced stay counts for none.
    correction_id: Mapped[uuid.UUID | None]
    replaced_by_id: Mapped[uuid.UUID | None]

    __table_args__ = (
        same_organization("attendance_record_id", "attendance_records"),
        same_organization("employee_id", "employees"),
        same_organization("business_location_id", "business_locations"),
        same_organization("correction_id", "attendance_corrections"),
        same_organization("replaced_by_id", "attendance_corrections"),
        UniqueConstraint("organization_id", "id"),
        # Nobody is in two places at once. Full name: the naming convention has no rule for these.
        ExcludeConstraint(
            (literal_column("employee_id"), "="),
            (
                func.tstzrange(literal_column("check_in_at"), literal_column("check_out_at")),
                "&&",
            ),
            using="gist",
            where=text("replaced_by_id IS NULL AND check_out_at IS NOT NULL"),
            name="ex_attendance_stays_no_overlap",
        ),
        Index(
            "uq_attendance_stays_open",
            "attendance_record_id",
            unique=True,
            postgresql_where=text("replaced_by_id IS NULL AND check_out_at IS NULL"),
        ),
        Index(None, "organization_id", "attendance_record_id"),
        Index(None, "organization_id", "employee_id", "check_in_at"),
        Index(None, "organization_id", "replaced_by_id"),
        CheckConstraint("check_out_at > check_in_at", name="in_order"),
        CheckConstraint(
            "(check_out_at IS NULL) = (check_out_method IS NULL)"
            " AND (check_out_at IS NULL) = (check_out_received_at IS NULL)",
            name="check_out_whole",
        ),
        enum_check("check_in_method", CheckMethod),
        enum_check("check_out_method", CheckMethod),
        enum_check("work_mode", WorkMode),
        enum_check("check_in_place", PlaceResult),
        enum_check("check_out_place", PlaceResult),
        CheckConstraint(
            "least(check_in_distance_meters, check_out_distance_meters) >= 0", name="distances"
        ),
    )
