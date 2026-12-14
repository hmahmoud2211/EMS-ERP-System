"""The employee directory: active employees' basic fields, and reporting lines (PERMISSIONS §4.1).

Every internal user may read it. Suspended employees and those who have left are not listed.
"""

import uuid
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import AccessContext
from app.modules.employees.models import Employee
from app.modules.employees.repositories.employees import EmployeeRepository
from app.shared.services.query import ListQuery, Page, paginate
from app.shared.services.records import found, organization_wide_scope


@dataclass(frozen=True)
class ReportingLineRecords:
    employee: Employee
    managers: list[Employee]
    direct_reports: list[Employee]


class DirectoryService:
    def __init__(self, session: AsyncSession, access: AccessContext) -> None:
        self.session = session
        self.repository = EmployeeRepository(session, organization_wide_scope(access))

    async def page(self, query: ListQuery) -> Page[Employee]:
        return await paginate(self.session, self.repository.directory(), query)

    async def get(self, employee_id: uuid.UUID) -> Employee:
        return found((await self.repository.find_active([employee_id])).get(employee_id))

    async def reporting_line(self, employee_id: uuid.UUID) -> ReportingLineRecords:
        """The chain up stops at the first manager who isn't active: the line is broken there."""
        employee = await self.get(employee_id)
        chain = await self.repository.manager_chain(employee_id)
        active = await self.repository.find_active(chain)
        managers: list[Employee] = []
        for manager_id in chain:
            if manager_id not in active:
                break
            managers.append(active[manager_id])
        reports = await self.repository.direct_reports(employee_id)
        return ReportingLineRecords(employee, managers, reports)
