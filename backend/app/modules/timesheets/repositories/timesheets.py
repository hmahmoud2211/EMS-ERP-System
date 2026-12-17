"""Queries for timesheets and their entries (Rule §11: never commits)."""

import uuid
from collections import defaultdict
from collections.abc import Collection
from datetime import date

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.approvals.interface import EmployeeRequestRepository
from app.modules.employees.interface import of_employees_in
from app.modules.timesheets.enums import TimesheetStatus
from app.modules.timesheets.models import Timesheet, TimesheetEntry
from app.shared.services.query import ListQuery, Page, paginate
from app.shared.services.scope import OrgScope


class TimesheetRepository(EmployeeRequestRepository[Timesheet]):
    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        super().__init__(session, Timesheet, organization_id)

    async def sent_in(self, scope: OrgScope, query: ListQuery) -> Page[Timesheet]:
        """Of the employees the scope reaches. A draft is its employee's alone."""
        statement = self.scoped(
            of_employees_in(scope, Timesheet.employee_id),
            Timesheet.status != TimesheetStatus.DRAFT,
        )
        return await paginate(self.session, statement, query)

    async def sent_by(self, scope: OrgScope, timesheet_id: uuid.UUID) -> Timesheet | None:
        """One of those."""
        return await self.one(
            Timesheet.id == timesheet_id,
            of_employees_in(scope, Timesheet.employee_id),
            Timesheet.status != TimesheetStatus.DRAFT,
        )

    async def of_week(
        self, employee_id: uuid.UUID, week_start: date, *, lock: bool = False
    ) -> Timesheet | None:
        return await self.one(
            Timesheet.employee_id == employee_id, Timesheet.week_starts_on == week_start, lock=lock
        )

    async def sent_for(
        self, employee_ids: Collection[uuid.UUID], week_start: date
    ) -> dict[uuid.UUID, Timesheet]:
        """By employee: what they sent for the week."""
        if not employee_ids:
            return {}
        sheets = await self.all(
            Timesheet.employee_id.in_(employee_ids),
            Timesheet.week_starts_on == week_start,
            Timesheet.status != TimesheetStatus.DRAFT,
        )
        return {each.employee_id: each for each in sheets}

    def senders(self, week_start: date) -> Select[uuid.UUID]:
        """The ids of those who sent the week."""
        return select(Timesheet.employee_id).where(
            Timesheet.organization_id == self.organization_id,
            Timesheet.week_starts_on == week_start,
            Timesheet.status != TimesheetStatus.DRAFT,
        )

    async def entries(
        self, timesheet_ids: Collection[uuid.UUID]
    ) -> dict[uuid.UUID, list[TimesheetEntry]]:
        """By sheet, in order."""
        by_sheet: dict[uuid.UUID, list[TimesheetEntry]] = defaultdict(list)
        if timesheet_ids:
            statement = (
                select(TimesheetEntry)
                .where(
                    TimesheetEntry.organization_id == self.organization_id,
                    TimesheetEntry.timesheet_id.in_(timesheet_ids),
                )
                .order_by(TimesheetEntry.timesheet_id, TimesheetEntry.position)
                .execution_options(populate_existing=True)
            )
            for entry in (await self.session.execute(statement)).scalars():
                by_sheet[entry.timesheet_id].append(entry)
        return by_sheet

    async def minutes(self, timesheet_ids: Collection[uuid.UUID]) -> dict[uuid.UUID, int]:
        """By sheet: what its entries add up to. One without any isn't there."""
        if not timesheet_ids:
            return {}
        statement = (
            select(TimesheetEntry.timesheet_id, func.sum(TimesheetEntry.minutes))
            .where(
                TimesheetEntry.organization_id == self.organization_id,
                TimesheetEntry.timesheet_id.in_(timesheet_ids),
            )
            .group_by(TimesheetEntry.timesheet_id)
        )
        return {sheet: int(total) for sheet, total in await self.session.execute(statement)}
