"""Public interface of `employees`, the only part other modules may import (ARCHITECTURE §6.2).

- `get_placement`: where a current employee sits, by employee id, for manager-based routing.
  The data scopes read placements by user account, through the placement provider that
  `employees` registers with the kernel (`placement.py`, D-072).
- `manager_chain` and `report_ids`: the reporting line, for manager-based approval routing
  (Phase 2) and the `team` scope.
- `manager_accounts` and `department_head_accounts`: the accounts that manager-based approval
  steps route to (D-089). Only active employees with an account count.
- `employee_account`: the account of one current employee, to notify them; `accounts_in`: those of
  everyone who works in a department, or in the organization (D-111).
- `login_account`: the account behind an employee code, and the employee's organization, so
  `auth` can sign people in with it where the organization allows it.
- `employee_names`: several employees' names, whatever their status, for records that name them;
  `employee_summaries`: the same with their codes (D-135).
- `employees_with_account`: the employee record of an account, for another module's query (D-135).
- `active_employee_ids`: which of some employees are active in the organization, for the
  employee fields of dynamic forms (D-090).
- `employees_in` and `of_employees_in`: the employees a scope reaches, with where they work and
  since when, and the query condition for another module's records about them (D-103).
- `employed_page`, with `EMPLOYED_SPEC`: the same, a page at a time, for another module's list of
  employees and days; `employed_during`: all of an organization's, for a job (D-104).
- `employed_from`: the query condition for records of those who haven't left by a day.
- `employee_text`: whose name and code another module's list of their records is searched by.
- `own_employee_id`: the employee record of a member of the organization, for what is their own;
  `own_record`: the same with the scope that reaches only them (`OwnRecord`), or `404`.
- `EmployeeSummary`: what other modules' responses show of an employee.
"""

import uuid
from collections.abc import Collection
from dataclasses import dataclass

from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.employees.enums import CURRENT_STATUSES, EmployeeStatus
from app.modules.employees.models import Employee
from app.modules.employees.placement import placement_of
from app.modules.employees.repositories.employees import EmployeeRepository
from app.modules.employees.repositories.employment import (
    Employment,
    employed_during,
    employed_from,
    employed_page,
    employee_text,
    employees_in,
    of_employees_in,
)
from app.modules.employees.repositories.specs import EMPLOYED_SPEC
from app.modules.employees.schemas.employees import EmployeeSummary
from app.modules.employees.services.own import OwnRecord, own_employee_id, own_record
from app.shared.services.placement import Placement
from app.shared.services.scope import DataScope, OrgScope, Reach

__all__ = [
    "EMPLOYED_SPEC",
    "EmployeeLogin",
    "EmployeeName",
    "EmployeeSummary",
    "Employment",
    "OwnRecord",
    "Placement",
    "accounts_in",
    "active_employee_ids",
    "department_head_accounts",
    "employed_during",
    "employed_from",
    "employed_page",
    "employee_account",
    "employee_names",
    "employee_summaries",
    "employee_text",
    "employees_in",
    "employees_with_account",
    "get_placement",
    "login_account",
    "manager_accounts",
    "manager_chain",
    "of_employees_in",
    "own_employee_id",
    "own_record",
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


async def manager_accounts(
    session: AsyncSession, organization_id: uuid.UUID, employee_id: uuid.UUID
) -> list[uuid.UUID | None]:
    """The accounts of the employee's managers, nearest first. None stands for a manager who is not
    active or has no account, so the list's positions stay the levels of the reporting line."""
    chain = await manager_chain(session, organization_id, employee_id)
    if not chain:
        return []
    statement = select(Employee.id, Employee.user_id).where(
        Employee.organization_id == organization_id,
        Employee.id.in_(chain),
        Employee.status == EmployeeStatus.ACTIVE,
    )
    accounts = {row.id: row.user_id for row in await session.execute(statement)}
    return [accounts.get(manager_id) for manager_id in chain]


async def employee_account(
    session: AsyncSession, organization_id: uuid.UUID, employee_id: uuid.UUID
) -> uuid.UUID | None:
    """None for whoever has left, or has no account."""
    statement = select(Employee.user_id).where(
        Employee.organization_id == organization_id,
        Employee.id == employee_id,
        Employee.status.in_(CURRENT_STATUSES),
    )
    return (await session.execute(statement)).scalar_one_or_none()


async def accounts_in(
    session: AsyncSession, organization_id: uuid.UUID, department_path: str | None = None
) -> frozenset[uuid.UUID]:
    """The accounts of those who work in the department with this path, or in one under it. None
    means the whole organization."""
    scope = OrgScope(organization_id, DataScope.ORGANIZATION)
    if department_path is not None:
        reach = Reach(department_paths=frozenset({department_path}))
        scope = OrgScope(organization_id, DataScope.DEPARTMENT, reach)
    statement = select(Employee.user_id).where(
        Employee.organization_id == organization_id,
        of_employees_in(scope, Employee.id),
        Employee.status.in_(CURRENT_STATUSES),
        Employee.user_id.is_not(None),
    )
    return frozenset(
        user_id for user_id in (await session.execute(statement)).scalars() if user_id is not None
    )


async def department_head_accounts(
    session: AsyncSession, organization_id: uuid.UUID, department_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, uuid.UUID]:
    """The account of each department's active head, for the departments that have one."""
    if not department_ids:
        return {}
    statement = select(Employee.department_id, Employee.user_id).where(
        Employee.organization_id == organization_id,
        Employee.department_id.in_(department_ids),
        Employee.is_department_head,
        Employee.status == EmployeeStatus.ACTIVE,
        Employee.user_id.is_not(None),
    )
    rows = await session.execute(statement)
    return {row.department_id: row.user_id for row in rows if row.user_id is not None}


async def active_employee_ids(
    session: AsyncSession, organization_id: uuid.UUID, employee_ids: Collection[uuid.UUID]
) -> set[uuid.UUID]:
    """The employees among `employee_ids` who are active in the organization."""
    if not employee_ids:
        return set()
    statement = select(Employee.id).where(
        Employee.organization_id == organization_id,
        Employee.id.in_(employee_ids),
        Employee.status == EmployeeStatus.ACTIVE,
    )
    return set((await session.execute(statement)).scalars())


@dataclass(frozen=True)
class EmployeeName:
    name_en: str | None
    name_ar: str | None


async def employee_names(
    session: AsyncSession, organization_id: uuid.UUID, employee_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, EmployeeName]:
    """The names of the organization's employees among `employee_ids`, former ones included."""
    if not employee_ids:
        return {}
    statement = select(Employee.id, Employee.full_name_en, Employee.full_name_ar).where(
        Employee.organization_id == organization_id, Employee.id.in_(employee_ids)
    )
    rows = await session.execute(statement)
    return {row.id: EmployeeName(row.full_name_en, row.full_name_ar) for row in rows}


async def employee_summaries(
    session: AsyncSession, organization_id: uuid.UUID, employee_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, EmployeeSummary]:
    """How the organization's employees among `employee_ids` show, former ones included."""
    if not employee_ids:
        return {}
    statement = select(Employee).where(
        Employee.organization_id == organization_id, Employee.id.in_(employee_ids)
    )
    found = (await session.execute(statement)).scalars()
    return {each.id: EmployeeSummary.model_validate(each) for each in found}


def employees_with_account(organization_id: uuid.UUID, user_id: uuid.UUID) -> Select[uuid.UUID]:
    """The ids of the current employee record of an account, for another module's query."""
    return select(Employee.id).where(
        Employee.organization_id == organization_id,
        Employee.user_id == user_id,
        Employee.status.in_(CURRENT_STATUSES),
    )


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
