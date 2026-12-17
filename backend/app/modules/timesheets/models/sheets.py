"""An employee's week, and what they did in it (DATABASE_SCHEMA §15, D-109)."""

import uuid
from datetime import date, datetime
from typing import Final

from sqlalchemy import CheckConstraint, Index, SmallInteger, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.modules.timesheets.enums import TimesheetStatus
from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin, VersionMixin
from app.shared.models.columns import between, enum_check, same_organization
from app.shared.models.tenant import TenantMixin

TIMESHEET: Final = "timesheets.timesheet"
REASON_MAX_LENGTH: Final = 1000
NOTE_MAX_LENGTH: Final = 500
MINUTES_IN_A_DAY: Final = 1440


class Timesheet(
    UuidPrimaryKeyMixin, TenantMixin, AuthoredMixin, TimestampMixin, VersionMixin, Base
):
    """One for each week. It begins as soon as its employee enters anything."""

    __tablename__ = "timesheets"
    __audit__ = AuditPolicy(TIMESHEET)

    # From the first time it is sent.
    number: Mapped[str | None] = mapped_column(String(60), sort_order=-80)
    employee_id: Mapped[uuid.UUID]
    week_starts_on: Mapped[date]
    status: Mapped[str] = mapped_column(String(20), server_default=TimesheetStatus.DRAFT.value)
    decided_at: Mapped[datetime | None]
    # Why it was opened again after it was approved, until it is sent once more.
    reopen_reason: Mapped[str | None] = mapped_column(String(REASON_MAX_LENGTH))

    __table_args__ = (
        same_organization("employee_id", "employees"),
        UniqueConstraint("organization_id", "id"),
        UniqueConstraint("organization_id", "number"),
        UniqueConstraint("organization_id", "employee_id", "week_starts_on"),
        Index(None, "organization_id", "week_starts_on"),
        enum_check("status", TimesheetStatus),
        CheckConstraint(
            f"number IS NOT NULL OR status = '{TimesheetStatus.DRAFT.value}'",
            name="number_once_sent",
        ),
    )


class TimesheetEntry(TenantMixin, TimestampMixin, Base):
    """Some time of a day, and what it went into."""

    __tablename__ = "timesheet_entries"
    __audit__ = AuditPolicy("timesheets.entry", entity_id="timesheet_id")

    timesheet_id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    # From 1, by day, and within a day as they were entered.
    position: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    work_date: Mapped[date]
    activity_code_id: Mapped[uuid.UUID]
    # Who it is charged to. Null: their own department's.
    cost_center_id: Mapped[uuid.UUID | None]
    minutes: Mapped[int] = mapped_column(SmallInteger)
    note: Mapped[str | None] = mapped_column(String(NOTE_MAX_LENGTH))

    __table_args__ = (
        same_organization("timesheet_id", "timesheets", ondelete="CASCADE"),
        same_organization("activity_code_id", "activity_codes"),
        same_organization("cost_center_id", "cost_centers"),
        Index(None, "organization_id", "timesheet_id"),
        Index(None, "organization_id", "activity_code_id"),
        Index(None, "organization_id", "cost_center_id"),
        between("minutes", (1, MINUTES_IN_A_DAY)),
    )
