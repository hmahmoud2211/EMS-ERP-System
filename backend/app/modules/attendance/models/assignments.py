"""What each employee works: a schedule from a day, and other shifts for a few days (D-103).

Two schedules of one employee never share a day, and neither do two shifts given to them. A shift
given for a day comes before their schedule.
"""

import uuid
from datetime import date
from typing import Any, Final

from sqlalchemy import CheckConstraint, Index, SmallInteger, String, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import ExcludeConstraint
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func, literal_column

from app.modules.attendance.enums import WorkMode
from app.modules.attendance.models.schedules import CYCLE_DAYS_RANGE
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import between, enum_check, same_organization
from app.shared.models.tenant import TenantMixin

# A month. Whoever works another shift for longer has another schedule.
SHIFT_MAX_DAYS: Final = 31


class AssignedDays(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin):
    """What both have: whose it is, its first and last day, and where they work then."""

    employee_id: Mapped[uuid.UUID]
    starts_on: Mapped[date]
    # The last day of it. Null: for good, which only a schedule can be.
    ends_on: Mapped[date | None]
    business_location_id: Mapped[uuid.UUID | None]


def _rules(table: str) -> tuple[Any, ...]:
    """The exclusion constraint is named in full: the naming convention has no rule for these. A
    range without an end goes on for good."""
    days = func.daterange(
        literal_column("starts_on"), literal_column("ends_on"), literal_column("'[]'")
    )
    return (
        same_organization("employee_id", "employees"),
        same_organization("business_location_id", "business_locations"),
        ExcludeConstraint(
            (literal_column("employee_id"), "="),
            (days, "&&"),
            using="gist",
            name=f"ex_{table}_no_overlap",
        ),
        UniqueConstraint("organization_id", "id"),
        Index(None, "organization_id", "employee_id"),
        Index(None, "organization_id", "business_location_id"),
    )


class ScheduleAssignment(AssignedDays, Base):
    __tablename__ = "schedule_assignments"
    __audit__ = AuditPolicy("attendance.schedule_assignment")

    work_schedule_id: Mapped[uuid.UUID]
    # How many days ahead of the schedule's own cycle they are: each crew of a rota has its own.
    cycle_offset: Mapped[int] = mapped_column(SmallInteger, server_default=text("0"))

    __table_args__ = (
        *_rules("schedule_assignments"),
        same_organization("work_schedule_id", "work_schedules"),
        Index(None, "organization_id", "work_schedule_id"),
        between("cycle_offset", (0, CYCLE_DAYS_RANGE[1] - 1)),
        CheckConstraint("ends_on >= starts_on", name="days_in_order"),
    )


class ShiftAssignment(AssignedDays, Base):
    """Worked whatever the schedule says, and on a holiday too. Without a shift: a day off."""

    __tablename__ = "shift_assignments"
    __audit__ = AuditPolicy("attendance.shift_assignment")

    shift_id: Mapped[uuid.UUID | None]
    work_mode: Mapped[str | None] = mapped_column(String(20))

    __table_args__ = (
        *_rules("shift_assignments"),
        same_organization("shift_id", "shifts"),
        Index(None, "organization_id", "shift_id"),
        CheckConstraint(
            "ends_on IS NOT NULL AND ends_on >= starts_on"
            f" AND ends_on - starts_on < {SHIFT_MAX_DAYS}",
            name="days_range",
        ),
        enum_check("work_mode", WorkMode),
        CheckConstraint("(shift_id IS NULL) = (work_mode IS NULL)", name="work_mode_with_shift"),
        CheckConstraint(
            "business_location_id IS NULL OR coalesce(work_mode, 'remote') <> 'remote'",
            name="location_where_worked",
        ),
    )
