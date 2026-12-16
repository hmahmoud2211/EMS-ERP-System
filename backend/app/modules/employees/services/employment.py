"""Employment status: suspend, reinstate, and end (API_CONVENTIONS §2: status changes are actions).

- `suspend`: active -> suspended. The person is still employed.
- `reinstate`: suspended or left -> active. The branch, department, team, position, and manager
  must all be active again.
- `end-employment`: active or suspended -> left, on `left_on`. Their direct reports must be
  assigned to another manager first, so no one reports to someone who has left. The contract in
  force ends with it (`contracts.py`).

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
from app.modules.employees.services.contracts import end_contracts
from app.shared.services.integrity import guarded_write
from app.shared.services.records import ACTIVE, apply
from app.shared.services.state_machine import StateMachine, Transition
from app.shared.services.usage import lock_usage
from app.shared.services.versioning import ensure_version

# D-034: the employment status machine. The action names are the routes' action names.
EMPLOYMENT: Final = StateMachine(
    Transition("suspend", {EmployeeStatus.ACTIVE}, EmployeeStatus.SUSPENDED),
    Transition("reinstate", {EmployeeStatus.SUSPENDED, EmployeeStatus.LEFT}, EmployeeStatus.ACTIVE),
    Transition(
        "end-employment", {EmployeeStatus.ACTIVE, EmployeeStatus.SUSPENDED}, EmployeeStatus.LEFT
    ),
)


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
        employee, target = await self._transition(employee_id, version, "suspend")
        return await self._move(employee, target)

    async def reinstate(self, employee_id: uuid.UUID, version: int) -> Employee:
        # Locks before reading the placement and manager, so neither is deactivated meanwhile.
        await lock_usage(self.session, self.scope.organization_id)
        await self.repository.lock_reporting_lines()
        employee, target = await self._transition(employee_id, version, "reinstate")
        if _has_inactive_placement(employee):
            raise employees_error(EmployeesError.PLACEMENT_INACTIVE)
        return await self._move(employee, target, left_on=None)

    async def end_employment(self, employee_id: uuid.UUID, version: int, left_on: date) -> Employee:
        await self.repository.lock_reporting_lines()
        await self.repository.lock(employee_id)  # No contract is added meanwhile.
        employee, target = await self._transition(employee_id, version, "end-employment")
        if left_on < employee.joined_on:
            detail = field_detail("left_on", FieldErrorCode.OUT_OF_RANGE)
            raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])
        if await self.repository.has_current_reports(employee.id):
            raise employees_error(EmployeesError.HAS_DIRECT_REPORTS)
        await end_contracts(self.session, employee, left_on)
        return await self._move(employee, target, left_on=left_on)

    async def _transition(
        self, employee_id: uuid.UUID, version: int, action: str
    ) -> tuple[Employee, EmployeeStatus]:
        employee = await self.get(employee_id)
        ensure_version(employee.version, version)
        return employee, EMPLOYMENT.target(action, employee.status)

    async def _move(self, employee: Employee, target: EmployeeStatus, **changes: Any) -> Employee:
        async with guarded_write(self.session, CONSTRAINTS):
            apply(employee, {"status": target, **changes})
        return await self._committed(employee.id)
