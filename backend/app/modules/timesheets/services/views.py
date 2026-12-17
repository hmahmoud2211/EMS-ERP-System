"""Read models of timesheets (D-109), with a fixed number of queries per page."""

import uuid
from collections.abc import Mapping, Sequence
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.approvals.interface import RecordApproval, current_approval
from app.modules.employees.interface import EmployeeSummary, employees_in
from app.modules.organizations.interface import CostCenter, find_all
from app.modules.timesheets.models import TIMESHEET, ActivityCode, Timesheet
from app.modules.timesheets.repositories.timesheets import TimesheetRepository
from app.modules.timesheets.schemas.sheets import (
    OwnWeekRead,
    TimesheetEntryRead,
    TimesheetListItem,
    TimesheetRead,
)
from app.modules.timesheets.services.own_weeks import OwnWeek
from app.modules.timesheets.weeks import Week
from app.shared.repositories.records import RecordRepository
from app.shared.services.scope import DataScope, OrgScope


class TimesheetViews:
    """Of sheets the caller may already see."""

    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        self.session = session
        self.organization_id = organization_id
        self.sheets = TimesheetRepository(session, organization_id)

    async def items(self, sheets: Sequence[Timesheet]) -> list[TimesheetListItem]:
        people = await self._people({each.employee_id for each in sheets})
        minutes = await self.sheets.minutes([each.id for each in sheets])
        return [
            TimesheetListItem.model_validate(
                _columns(each)
                | {
                    "employee": people[each.employee_id],
                    "week_ends_on": Week(each.week_starts_on).end,
                    "minutes": minutes.get(each.id, 0),
                }
            )
            for each in sheets
        ]

    async def sheet(self, sheet: Timesheet) -> TimesheetRead:
        [item] = await self.items([sheet])
        state = await current_approval(self.session, self.organization_id, TIMESHEET, sheet.id)
        return TimesheetRead(
            **item.model_dump(),
            entries=await self._entries(sheet.id),
            reopen_reason=sheet.reopen_reason,
            approval=RecordApproval.model_validate(state) if state is not None else None,
        )

    async def own_week(self, own: OwnWeek) -> OwnWeekRead:
        return OwnWeekRead(
            starts_on=own.week.start,
            ends_on=own.week.end,
            version=own.sheet.version if own.sheet is not None else None,
            can_change=own.can_change,
            timesheet=await self.sheet(own.sheet) if own.sheet is not None else None,
        )

    async def _entries(self, timesheet_id: uuid.UUID) -> list[TimesheetEntryRead]:
        rows = (await self.sheets.entries([timesheet_id]))[timesheet_id]
        activities = await RecordRepository(self.session, ActivityCode, self.organization_id).among(
            {each.activity_code_id for each in rows}
        )
        centers = await find_all(
            self.session,
            self.organization_id,
            CostCenter,
            {each.cost_center_id for each in rows if each.cost_center_id is not None},
        )
        return [
            TimesheetEntryRead.model_validate(
                _columns(each)
                | {
                    "activity_code": activities[each.activity_code_id],
                    "cost_center": centers.get(each.cost_center_id)
                    if each.cost_center_id is not None
                    else None,
                }
            )
            for each in rows
        ]

    async def _people(self, employee_ids: set[uuid.UUID]) -> Mapping[uuid.UUID, EmployeeSummary]:
        scope = OrgScope(self.organization_id, DataScope.ORGANIZATION)
        employed = await employees_in(self.session, scope, employee_ids)
        return {employee_id: each.summary for employee_id, each in employed.items()}


def _columns(record: Any) -> dict[str, Any]:
    return {column.key: getattr(record, column.key) for column in record.__table__.columns}
