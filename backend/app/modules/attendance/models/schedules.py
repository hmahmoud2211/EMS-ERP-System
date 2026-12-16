"""Shifts, and the schedules that repeat them (DATABASE_SCHEMA §15, D-103).

A schedule repeats every week, or every so many days from a day it names, such as two days on, two
nights on, and four days off. The organization enters its own: no working time is built in.
"""

import uuid
from datetime import date, time
from typing import Final

from sqlalchemy import CheckConstraint, Index, SmallInteger, String, UniqueConstraint, text, true
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.attendance.enums import WorkMode
from app.modules.organizations.interface import RecordStatus
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import any_present, between, enum_check, same_organization
from app.shared.models.tenant import TenantMixin

DAYS_IN_WEEK: Final = 7
# Sixteen weeks: longer than any rotation between a site and home.
CYCLE_DAYS_RANGE: Final = (1, 112)
BREAK_MINUTES_RANGE: Final = (0, 720)
MINUTES_IN_DAY: Final = 1440


class Shift(UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base):
    """Hours to work on one day. The shift belongs to the day it begins on."""

    __tablename__ = "shifts"
    __audit__ = AuditPolicy("attendance.shift")

    code: Mapped[str] = mapped_column(String(20), sort_order=-80)
    name_en: Mapped[str | None] = mapped_column(String(200))
    name_ar: Mapped[str | None] = mapped_column(String(200))
    start_time: Mapped[time]
    # Of the next day, unless it is later than the start: 20:00 to 08:00 is twelve hours, and
    # 08:00 to 08:00 is twenty-four.
    end_time: Mapped[time]
    # Rest within the shift, which isn't counted as worked.
    break_minutes: Mapped[int] = mapped_column(SmallInteger, server_default=text("0"))
    status: Mapped[str] = mapped_column(
        String(20), server_default=RecordStatus.ACTIVE.value, sort_order=90
    )

    @property
    def ends_next_day(self) -> bool:
        return self.end_time <= self.start_time

    @property
    def duration_minutes(self) -> int:
        """From its start to its end, the break included."""
        minutes = _minute(self.end_time) - _minute(self.start_time)
        return minutes + MINUTES_IN_DAY if self.ends_next_day else minutes

    __table_args__ = (
        UniqueConstraint("organization_id", "code"),
        UniqueConstraint("organization_id", "id"),
        between("break_minutes", BREAK_MINUTES_RANGE),
        any_present("name_present", "name_en", "name_ar"),
        enum_check("status", RecordStatus),
    )


def _minute(clock: time) -> int:
    return clock.hour * 60 + clock.minute


class WorkSchedule(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    """Which shift is worked on each day of a cycle, again and again."""

    __tablename__ = "work_schedules"
    __audit__ = AuditPolicy("attendance.work_schedule")

    code: Mapped[str] = mapped_column(String(20), sort_order=-80)
    name_en: Mapped[str | None] = mapped_column(String(200))
    name_ar: Mapped[str | None] = mapped_column(String(200))
    cycle_days: Mapped[int] = mapped_column(SmallInteger, server_default=str(DAYS_IN_WEEK))
    # A day 1 of the cycle, whichever. Null: it repeats weekly, and its days are ISO weekdays.
    cycle_starts_on: Mapped[date | None]
    # Where its hours are worked. Null: the time zone of the employee's work calendar.
    timezone: Mapped[str | None] = mapped_column(String(64))
    # Whether the holidays of the employee's work calendar are days off. Around the clock they
    # aren't.
    follows_holidays: Mapped[bool] = mapped_column(server_default=true())
    status: Mapped[str] = mapped_column(
        String(20), server_default=RecordStatus.ACTIVE.value, sort_order=90
    )

    @property
    def is_weekly(self) -> bool:
        return self.cycle_starts_on is None

    def day_on(self, on: date, offset: int) -> int:
        """The day of the cycle a date is, from 1, for somebody `offset` days ahead of it."""
        if self.cycle_starts_on is None:
            return on.isoweekday()
        return ((on - self.cycle_starts_on).days + offset) % self.cycle_days + 1

    __table_args__ = (
        UniqueConstraint("organization_id", "code"),
        UniqueConstraint("organization_id", "id"),
        between("cycle_days", CYCLE_DAYS_RANGE),
        CheckConstraint(
            f"cycle_starts_on IS NOT NULL OR cycle_days = {DAYS_IN_WEEK}", name="weekly_cycle"
        ),
        any_present("name_present", "name_en", "name_ar"),
        enum_check("status", RecordStatus),
    )


class WorkScheduleDay(TenantMixin, TimestampMixin, Base):
    """A day of the cycle that is worked. A day without a row is off."""

    __tablename__ = "work_schedule_days"
    __audit__ = AuditPolicy("attendance.work_schedule_day", entity_id="work_schedule_id")

    work_schedule_id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    # From 1. Of a weekly schedule, the ISO weekday: Monday is 1, Sunday is 7.
    day: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    shift_id: Mapped[uuid.UUID]
    work_mode: Mapped[str] = mapped_column(String(20), server_default=WorkMode.OFFICE.value)

    __table_args__ = (
        same_organization("work_schedule_id", "work_schedules", ondelete="CASCADE"),
        same_organization("shift_id", "shifts"),
        Index(None, "organization_id", "work_schedule_id"),
        Index(None, "organization_id", "shift_id"),
        between("day", CYCLE_DAYS_RANGE),
        enum_check("work_mode", WorkMode),
    )
