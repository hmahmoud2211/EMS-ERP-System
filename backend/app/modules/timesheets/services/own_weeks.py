"""A week of the signed-in person's own (D-109): what they entered for it, and saving it.

A draft may be saved on a device without a network and arrive later (Rule §21), so saving the same
entries again changes nothing and isn't a conflict, whatever version it was based on.
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.approvals.interface import lock_approval
from app.modules.employees.interface import Employment, OwnRecord, employees_in
from app.modules.organizations.interface import Organization
from app.modules.timesheets.enums import EDITABLE, TimesheetStatus
from app.modules.timesheets.models import TIMESHEET, Timesheet
from app.modules.timesheets.repositories.timesheets import TimesheetRepository
from app.modules.timesheets.schemas.sheets import TimesheetSave
from app.modules.timesheets.services.entries import (
    DaysWorked,
    check_entries,
    in_order,
    same,
    write_entries,
)
from app.modules.timesheets.services.setup import lock_employee, lock_setup, week_start_of
from app.modules.timesheets.weeks import Week, week_of
from app.shared.services.records import found
from app.shared.services.versioning import ensure_version


@dataclass(frozen=True, slots=True)
class OwnWeek:
    week: Week
    sheet: Timesheet | None
    can_change: bool


class OwnWeeks:
    def __init__(self, session: AsyncSession, own: OwnRecord, now: datetime) -> None:
        self.session = session
        self.own = own
        self.organization_id = own.organization_id
        self.now = now
        self.sheets = TimesheetRepository(session, own.organization_id)

    async def read(self, day: date) -> OwnWeek:
        """The week the day is in."""
        week = await self._week(day)
        sheet = await self.sheets.of_week(self.own.employee_id, week.start)
        days = DaysWorked.of(week, await self._employment(), await self._today())
        is_open = sheet is None or sheet.status in EDITABLE
        return OwnWeek(week, sheet, can_change=is_open and days.any)

    async def save(self, day: date, payload: TimesheetSave) -> OwnWeek:
        """All of the week, in place of what it had. `409` once somebody is deciding on it or has
        approved it, and when it changed since the version the client read."""
        week, sheet = await self._locked(day)
        rows = (await self.sheets.entries([sheet.id]))[sheet.id] if sheet is not None else []
        entries = in_order(payload.entries)
        if same(rows, entries):
            return await self.read(day)
        if sheet is not None and sheet.status not in EDITABLE:
            raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
        ensure_version(sheet.version if sheet is not None else 0, payload.version or 0)
        days = await self._days(week)
        await check_entries(self.session, self.organization_id, payload.entries, days, rows)
        if sheet is None:
            sheet = Timesheet(
                id=uuid.uuid7(),
                organization_id=self.organization_id,
                employee_id=self.own.employee_id,
                week_starts_on=week.start,
                status=TimesheetStatus.DRAFT,
            )
            self.session.add(sheet)
            await self.session.flush()
        else:
            # Its entries are rows of their own: touching the sheet bumps its version as well.
            sheet.updated_at = datetime.now(UTC)
        await write_entries(self.session, sheet, rows, entries)
        await self.session.commit()
        return await self.read(day)

    async def _locked(self, day: date) -> tuple[Week, Timesheet | None]:
        """Locked after its approval, the order an approver's decision takes too."""
        week = await self._week(day)
        sheet = await self.sheets.of_week(self.own.employee_id, week.start)
        if sheet is not None:
            await lock_approval(self.session, self.organization_id, TIMESHEET, sheet.id)
        await lock_employee(self.session, self.own.employee_id)
        if sheet is None:
            await lock_setup(self.session, self.organization_id)
            week = await self._week(day)
        return week, await self.sheets.of_week(self.own.employee_id, week.start, lock=True)

    async def _days(self, week: Week) -> DaysWorked:
        """`422` for a week to come, or one that they didn't work here."""
        employment, today = await self._employment(), await self._today()
        days = DaysWorked.of(week, employment, today)
        if not days.any:
            last = min(today, employment.left_on or today)
            bounds = {"min": employment.joined_on.isoformat(), "max": last.isoformat()}
            detail = field_detail("day", FieldErrorCode.OUT_OF_RANGE, bounds)
            raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])
        return days

    async def _week(self, day: date) -> Week:
        return week_of(day, await week_start_of(self.session, self.organization_id))

    async def _employment(self) -> Employment:
        employee_id = self.own.employee_id
        reached = await employees_in(self.session, self.own.scope, [employee_id])
        return found(reached.get(employee_id))

    async def _today(self) -> date:
        organization = await self.session.get_one(Organization, self.organization_id)
        return self.now.astimezone(ZoneInfo(organization.timezone)).date()
