"""Public interface of `employees`, the only part other modules may import (ARCHITECTURE §6.2).

- `get_placement`: where a current employee sits, by employee id, for manager-based routing.
  The data scopes read placements by user account, through the placement provider that
  `employees` registers with the kernel (`placement.py`, D-072).
- `manager_chain` and `report_ids`: the reporting line, for manager-based approval routing
  (Phase 2) and the `team` scope.
- `login_account`: the account behind an employee code, and the employee's organization, so
  `auth` can sign people in with it where the organization allows it.
"""

import uuid
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.employees.enums import CURRENT_STATUSES
from app.modules.employees.models import Employee
from app.modules.employees.placement import placement_of
from app.modules.employees.repositories.employees import EmployeeRepository
from app.shared.services.placement import Placement
from app.shared.services.scope import DataScope, OrgScope

__all__ = [
    "EmployeeLogin",
    "Placement",
    "get_placement",
    "login_account",
    "manager_chain",
    "report_ids",
]


@dataclass(frozen=True)
class EmployeeLogin:
    user_id: uuid.UUID
    organization_id: uuid.UUID


def _repository(session: AsyncSession, organization_id: uuid.UUID) -> EmployeeRepository:
    return EmployeeRepository(session, OrgScope(organization_id, DataScope.ORGANIZATION))


async def get_placement(
    session: AsyncSession, organization_id: uuid.UUID, employee_id: uuid.UUID
) -> Placement | None:
    """The placement of someone still employed (active or suspended) in the organization."""
    employee = await _repository(session, organization_id).get(employee_id)
    if employee is None or employee.status not in CURRENT_STATUSES:
        return None
    return placement_of(employee)


async def manager_chain(
    session: AsyncSession, organization_id: uuid.UUID, employee_id: uuid.UUID
) -> list[uuid.UUID]:
    """The employee's managers, nearest first, whatever their status."""
    return await _repository(session, organization_id).manager_chain(employee_id)


async def report_ids(
    session: AsyncSession, organization_id: uuid.UUID, employee_id: uuid.UUID
) -> list[uuid.UUID]:
    """Everyone below the employee in the reporting line, direct reports first."""
    return await _repository(session, organization_id).report_ids(employee_id)


async def login_account(session: AsyncSession, employee_code: str) -> EmployeeLogin | None:
    """The account of a current employee with one, by code. Codes are unique in the deployment
    (A-010)."""
    statement = select(Employee.user_id, Employee.organization_id).where(
        Employee.employee_code == employee_code.strip().upper(),
        Employee.status.in_(CURRENT_STATUSES),
        Employee.user_id.is_not(None),
    )
    row = (await session.execute(statement)).one_or_none()
    if row is None or row.user_id is None:
        return None
    return EmployeeLogin(row.user_id, row.organization_id)
