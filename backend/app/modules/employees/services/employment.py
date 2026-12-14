"""Employment status: suspend, reinstate, and end (API_CONVENTIONS §2: status changes are actions).

- `suspend`: active -> suspended. The person is still employed.
- `reinstate`: suspended or left -> active. The branch, department, team, position, and manager
  must all be active again.
- `end-employment`: active or suspended -> left, on `left_on`. Their direct reports must be
  assigned to another manager first, so no one reports to someone who has left.

Reinstating and ending take the same locks as placement and manager changes, so these rules hold
under concurrent requests too.
"""

import uuid
from datetime import date
from typing import Any, Final

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.employees.enums import EmployeeStatus
from app.modules.employees.exceptions import EmployeesError, employees_error
from app.modules.employees.models import Employee
from app.modules.employees.services.base import CONSTRAINTS, EmployeeServiceBase
from app.shared.services.integrity import guarded_write
from app.shared.services.records import ACTIVE, apply
from app.shared.services.usage import lock_usage
from app.shared.services.versioning import ensure_version

# Target status -> the statuses it can be reached from.
ALLOWED_FROM: Final = {
    EmployeeStatus.SUSPENDED: frozenset({EmployeeStatus.ACTIVE}),
    EmployeeStatus.ACTIVE: frozenset({EmployeeStatus.SUSPENDED, EmployeeStatus.LEFT}),
    EmployeeStatus.LEFT: frozenset({EmployeeStatus.ACTIVE, EmployeeStatus.SUSPENDED}),
}


def _has_inactive_placement(employee: Employee) -> bool:
    placement = (
        employee.branch,
        employee.department,
        employee.team,
        employee.job_position,
        employee.manager,
    )
    return any(record is not None and record.status != ACTIVE for record in placement)


class EmploymentService(EmployeeServiceBase):
    async def suspend(self, employee_id: uuid.UUID, version: int) -> Employee:
        employee = await self._transition(employee_id, version, EmployeeStatus.SUSPENDED)
        return await self._move(employee, EmployeeStatus.SUSPENDED)

    async def reinstate(self, employee_id: uuid.UUID, version: int) -> Employee:
        # Locks before reading the placement and manager, so neither is deactivated meanwhile.
        await lock_usage(self.session, self.scope.organization_id)
        await self.repository.lock_reporting_lines()
        employee = await self._transition(employee_id, version, EmployeeStatus.ACTIVE)
        if _has_inactive_placement(employee):
            raise employees_error(EmployeesError.PLACEMENT_INACTIVE)
        return await self._move(employee, EmployeeStatus.ACTIVE, left_on=None)

    async def end_employment(self, employee_id: uuid.UUID, version: int, left_on: date) -> Employee:
        await self.repository.lock_reporting_lines()
        employee = await self._transition(employee_id, version, EmployeeStatus.LEFT)
        if left_on < employee.joined_on:
            detail = field_detail("left_on", FieldErrorCode.OUT_OF_RANGE)
            raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])
        if await self.repository.has_current_reports(employee.id):
            raise employees_error(EmployeesError.HAS_DIRECT_REPORTS)
        return await self._move(employee, EmployeeStatus.LEFT, left_on=left_on)

    async def _transition(
        self, employee_id: uuid.UUID, version: int, target: EmployeeStatus
    ) -> Employee:
        employee = await self.get(employee_id)
        ensure_version(employee.version, version)
        if employee.status not in ALLOWED_FROM[target]:
            raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
        return employee

    async def _move(self, employee: Employee, target: EmployeeStatus, **changes: Any) -> Employee:
        async with guarded_write(self.session, CONSTRAINTS):
            apply(employee, {"status": target, **changes})
        return await self._committed(employee.id)
