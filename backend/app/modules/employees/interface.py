"""Public interface of `employees`, the only part other modules may import (ARCHITECTURE §6.2).

- `get_placement`: where a current employee sits, for the `branch`, `department`, and `team`
  data scopes. `access` reads it through the placement provider that `employees` registers once
  employee records are linked to user accounts (P1-09, P1-12).
- `manager_chain` and `report_ids`: the reporting line, for manager-based approval routing
  (Phase 2) and the `team` scope.
- `login_user_id`: the account behind an employee code, so `auth` can sign people in with it.
"""

import uuid
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.employees.enums import CURRENT_STATUSES
from app.modules.employees.models import Employee
from app.modules.employees.repositories.employees import EmployeeRepository
from app.shared.services.scope import DataScope, OrgScope

__all__ = ["Placement", "get_placement", "login_user_id", "manager_chain", "report_ids"]


@dataclass(frozen=True)
class Placement:
    employee_id: uuid.UUID
    organization_id: uuid.UUID
    branch_id: uuid.UUID
    department_id: uuid.UUID
    # `/<root id>/…/<department id>/`: the department and its sub-departments share this prefix.
    department_path: str
    team_id: uuid.UUID | None
    job_position_id: uuid.UUID | None
    is_department_head: bool
    is_team_lead: bool


def _repository(session: AsyncSession, organization_id: uuid.UUID) -> EmployeeRepository:
    return EmployeeRepository(session, OrgScope(organization_id, DataScope.ORGANIZATION))


async def get_placement(
    session: AsyncSession, organization_id: uuid.UUID, employee_id: uuid.UUID
) -> Placement | None:
    """The placement of someone still employed (active or suspended) in the organization."""
    employee = await _repository(session, organization_id).get(employee_id)
    if employee is None or employee.status not in CURRENT_STATUSES:
        return None
    return Placement(
        employee_id=employee.id,
        organization_id=employee.organization_id,
        branch_id=employee.branch_id,
        department_id=employee.department_id,
        department_path=employee.department.path,
        team_id=employee.team_id,
        job_position_id=employee.job_position_id,
        is_department_head=employee.is_department_head,
        is_team_lead=employee.is_team_lead,
    )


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


async def login_user_id(session: AsyncSession, employee_code: str) -> uuid.UUID | None:
    """The account of a current employee, by code. Codes are unique in the deployment (A-010)."""
    statement = select(Employee.user_id).where(
        Employee.employee_code == employee_code.strip().upper(),
        Employee.status.in_(CURRENT_STATUSES),
    )
    return (await session.execute(statement)).scalar_one_or_none()
