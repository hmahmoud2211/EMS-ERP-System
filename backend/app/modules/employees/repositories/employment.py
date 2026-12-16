"""The employees a scope reaches, for modules that keep records about them, such as attendance
(D-103). `interface.py` offers these."""

import uuid
from collections.abc import Collection
from dataclasses import dataclass
from datetime import date
from typing import Any

from sqlalchemy import ColumnElement, or_, select, true
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.employees.models import Employee
from app.modules.employees.repositories.employees import EmployeeRepository
from app.modules.employees.repositories.reach import in_reach
from app.modules.employees.schemas.employees import EmployeeSummary
from app.shared.services.scope import OrgScope


@dataclass(frozen=True)
class Employment:
    """Who an employee is, and where and from when to when they are employed."""

    summary: EmployeeSummary
    branch_id: uuid.UUID
    joined_on: date
    # Their last working day. None while they are employed, suspended or not.
    left_on: date | None


async def employees_in(
    session: AsyncSession, scope: OrgScope, employee_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, Employment]:
    """The employees among `employee_ids` that the scope reaches, former ones included."""
    if not employee_ids:
        return {}
    statement = EmployeeRepository(session, scope).scoped().where(Employee.id.in_(employee_ids))
    return {
        employee.id: Employment(
            EmployeeSummary.model_validate(employee),
            employee.branch_id,
            employee.joined_on,
            employee.left_on,
        )
        for employee in (await session.execute(statement)).scalars()
    }


def of_employees_in(scope: OrgScope, employee_id: Any) -> ColumnElement[bool]:
    """The records whose employee the scope reaches, for a query already filtered to its
    organization. `employee_id` is their column."""
    reach = scope.narrow_reach
    if reach is None:
        return true()
    reached = select(Employee.id).where(scope.where(Employee.organization_id), in_reach(reach))
    condition: ColumnElement[bool] = employee_id.in_(reached)
    return condition


def employed_from(organization_id: uuid.UUID, employee_id: Any, day: date) -> ColumnElement[bool]:
    """The records whose employee works for the organization on `day` or later: whoever has left
    keeps what they were given, but it no longer counts."""
    employed = select(Employee.id).where(
        Employee.organization_id == organization_id,
        or_(Employee.left_on.is_(None), Employee.left_on >= day),
    )
    condition: ColumnElement[bool] = employee_id.in_(employed)
    return condition
