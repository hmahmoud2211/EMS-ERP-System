"""A sheet's way through the approval engine (D-109). What is in it is `own_weeks`', and opening an
approved one again is `reopening`'s."""

import uuid
from datetime import date
from decimal import Decimal
from typing import ClassVar

from app.core.exceptions import AppError
from app.modules.approvals.interface import EmployeeRequestService
from app.modules.employees.interface import own_employee_id
from app.modules.timesheets.enums import EDITABLE, TimesheetStatus
from app.modules.timesheets.exceptions import TimesheetError, timesheet_error
from app.modules.timesheets.models import TIMESHEET, Timesheet
from app.modules.timesheets.permissions import VIEW
from app.modules.timesheets.repositories.timesheets import TimesheetRepository
from app.modules.timesheets.schemas.sheets import TimesheetSubmit, TimesheetWithdraw
from app.modules.timesheets.services.numbers import TIMESHEET_NUMBERS
from app.modules.timesheets.services.setup import lock_employee
from app.modules.timesheets.weeks import Week
from app.shared.services.approvables import FactValue


class TimesheetService(EmployeeRequestService[Timesheet]):
    model = Timesheet
    entity_type = TIMESHEET
    numbers = TIMESHEET_NUMBERS
    view_permission = VIEW
    unavailable: ClassVar[AppError] = timesheet_error(TimesheetError.APPROVAL_UNAVAILABLE)
    lock = staticmethod(lock_employee)

    async def submit(self, timesheet_id: uuid.UUID, payload: TimesheetSubmit) -> Timesheet:
        """One's own. A returned one goes back to whoever returned it, and any other begins an
        approval of its own."""
        sheet = await self._to_change(timesheet_id, payload.version, EDITABLE)
        facts = await self._facts(sheet)
        sheet.reopen_reason = None
        if sheet.status == TimesheetStatus.RETURNED:
            return await self._resubmit(sheet, facts)
        kind = await self._chosen(payload.request_type_id)
        sheet.number = sheet.number or await self._number()
        sheet.status = TimesheetStatus.IN_REVIEW
        sheet.decided_at = None
        await self.session.flush()  # Before the engine, whose outcome may already move it on.
        return await self._submit(sheet, kind, facts)

    async def withdraw(self, timesheet_id: uuid.UUID, payload: TimesheetWithdraw) -> Timesheet:
        """Once returned, or in review where its workflow allows it. It is a draft again."""
        sheet = await self._to_change(timesheet_id, payload.version)
        return await self._cancel(sheet, payload.comment)

    async def _may_read(self, request: Timesheet) -> bool:
        """A draft is its employee's alone."""
        if request.status != TimesheetStatus.DRAFT:
            return await super()._may_read(request)
        return request.employee_id == await own_employee_id(self.session, self.member)

    async def _facts(self, sheet: Timesheet) -> dict[str, FactValue]:
        """How much, and how long after its week, for the workflow. `409` for an empty one."""
        repository = TimesheetRepository(self.session, self.organization_id)
        minutes = (await repository.minutes([sheet.id])).get(sheet.id, 0)
        if not minutes:
            raise timesheet_error(TimesheetError.EMPTY)
        late = days_late(sheet.week_starts_on, await self._today())
        return {"minutes": Decimal(minutes), "days_late": Decimal(late)}


def days_late(week_start: date, today: date) -> int:
    """How long ago the week ended. 0 before that."""
    return max(0, (today - Week(week_start).end).days)
