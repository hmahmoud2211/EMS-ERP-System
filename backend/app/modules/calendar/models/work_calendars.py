"""Work calendars: which days and hours are worked, and the holidays (DATABASE_SCHEMA §12, D-093).

An organization's default calendar applies to every branch that doesn't use another one. Nothing
is built in: the working week and the holidays are the organization's to enter (A-003).
"""

import uuid
from datetime import date, time
from typing import Final

from sqlalchemy import (
    CheckConstraint,
    Index,
    SmallInteger,
    String,
    UniqueConstraint,
    false,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import any_present, between, same_organization
from app.shared.models.tenant import TenantMixin

# ISO 8601: Monday is 1, Sunday is 7.
WEEKDAY_RANGE: Final = (1, 7)
HOLIDAY_MAX_DAYS: Final = 31


class WorkCalendar(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    __tablename__ = "work_calendars"
    __audit__ = AuditPolicy("calendar.work_calendar")

    name_en: Mapped[str | None] = mapped_column(String(200))
    name_ar: Mapped[str | None] = mapped_column(String(200))
    # Where its hours are worked. Null: the organization's time zone.
    timezone: Mapped[str | None] = mapped_column(String(64))
    is_default: Mapped[bool] = mapped_column(server_default=false())

    __table_args__ = (
        UniqueConstraint("organization_id", "id"),
        Index(
            "uq_work_calendars_default",
            "organization_id",
            unique=True,
            postgresql_where=text("is_default"),
        ),
        any_present("name_present", "name_en", "name_ar"),
    )


class WorkCalendarDay(TenantMixin, TimestampMixin, Base):
    """A day of the working week, with its hours. A weekday without a row is a day off."""

    __tablename__ = "work_calendar_days"
    __audit__ = AuditPolicy("calendar.work_calendar_day", entity_id="work_calendar_id")

    work_calendar_id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    weekday: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    start_time: Mapped[time]
    end_time: Mapped[time]

    __table_args__ = (
        same_organization("work_calendar_id", "work_calendars", ondelete="CASCADE"),
        Index(None, "organization_id", "work_calendar_id"),
        between("weekday", WEEKDAY_RANGE),
        CheckConstraint("end_time > start_time", name="hours_in_order"),
    )


class WorkCalendarBranch(TenantMixin, TimestampMixin, Base):
    """A branch that uses a calendar other than the organization's default. It has one at most."""

    __tablename__ = "work_calendar_branches"
    __audit__ = AuditPolicy("calendar.work_calendar_branch", entity_id="work_calendar_id")

    branch_id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    work_calendar_id: Mapped[uuid.UUID]

    __table_args__ = (
        same_organization("branch_id", "branches"),
        same_organization("work_calendar_id", "work_calendars", ondelete="CASCADE"),
        Index(None, "organization_id", "work_calendar_id"),
    )


class PublicHoliday(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    """A holiday of one or more days in a row. Holidays may overlap: a day is off once."""

    __tablename__ = "public_holidays"
    __audit__ = AuditPolicy("calendar.public_holiday")

    work_calendar_id: Mapped[uuid.UUID]
    name_en: Mapped[str | None] = mapped_column(String(200))
    name_ar: Mapped[str | None] = mapped_column(String(200))
    starts_on: Mapped[date]
    # The last day of it.
    ends_on: Mapped[date]
    is_half_day: Mapped[bool] = mapped_column(server_default=false())

    __table_args__ = (
        same_organization("work_calendar_id", "work_calendars", ondelete="CASCADE"),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("work_calendar_id", "starts_on"),
        Index(None, "organization_id", "work_calendar_id"),
        any_present("name_present", "name_en", "name_ar"),
        CheckConstraint(
            f"ends_on >= starts_on AND ends_on - starts_on < {HOLIDAY_MAX_DAYS}", name="days_range"
        ),
        CheckConstraint("NOT is_half_day OR ends_on = starts_on", name="half_day_single"),
    )
