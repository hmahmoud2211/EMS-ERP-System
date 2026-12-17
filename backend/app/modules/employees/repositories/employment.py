"""The employees a scope reaches, for modules that keep records about them, such as attendance
(D-103). `interface.py` offers these."""

import uuid
from collections.abc import Collection
from dataclasses import dataclass
from datetime import date
from typing import Any

from sqlalchemy import ColumnElement, Select, func, or_, select, true
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute, aliased

from app.modules.employees.enums import EmployeeStatus
from app.modules.employees.models import Employee
from app.modules.employees.repositories.employees import EmployeeRepository
from app.modules.employees.repositories.reach import in_reach
from app.modules.employees.schemas.employees import EmployeeSummary
from app.shared.services.query import ListQuery, Page, paginate
from app.shared.services.scope import OrgScope


@dataclass(frozen=True)
class Employment:
    """Who an employee is, and where and from when to when they are employed."""

    summary: EmployeeSummary
    branch_id: uuid.UUID
    # Neither suspended nor gone.
    is_active: bool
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
    return {each.id: _employment(each) for each in (await session.execute(statement)).scalars()}


async def employed_page(
    session: AsyncSession,
    scope: OrgScope,
    query: ListQuery,
    first: date,
    last: date,
    *,
    but: Select[uuid.UUID] | None = None,
) -> Page[Employment]:
    """Those the scope reaches who were employed on any day from `first` to `last`, listed by
    `EMPLOYED_SPEC`. `but` selects the ids of those to leave out."""
    statement = EmployeeRepository(session, scope).scoped().where(*_employed(first, last))
    if but is not None:
        statement = statement.where(Employee.id.not_in(but))
    page = await paginate(session, statement, query)
    return Page(
        items=[_employment(employee) for employee in page.items],
        limit=page.limit,
        has_more=page.has_more,
        next_cursor=page.next_cursor,
        total=page.total,
    )


async def employed_during(
    session: AsyncSession, organization_id: uuid.UUID, first: date, last: date
) -> list[Employment]:
    """Everyone in the organization who was employed on any of those days, in order of id: for a
    job, never for a response."""
    conditions = (Employee.organization_id == organization_id, *_employed(first, last))
    statement = select(Employee).where(*conditions).order_by(Employee.id)
    return [_employment(each) for each in (await session.execute(statement)).scalars()]


def _employed(first: date, last: date) -> tuple[ColumnElement[bool], ...]:
    return (
        Employee.joined_on <= last,
        or_(Employee.left_on.is_(None), Employee.left_on >= first),
    )


def _employment(employee: Employee) -> Employment:
    return Employment(
        EmployeeSummary.model_validate(employee),
        employee.branch_id,
        employee.status == EmployeeStatus.ACTIVE,
        employee.joined_on,
        employee.left_on,
    )


def of_employees_in(scope: OrgScope, employee_id: Any) -> ColumnElement[bool]:
    """The records whose employee the scope reaches, for a query already filtered to its
    organization. `employee_id` is their column."""
    reach = scope.narrow_reach
    if reach is None:
        return true()
    reached = select(Employee.id).where(scope.where(Employee.organization_id), in_reach(reach))
    condition: ColumnElement[bool] = employee_id.in_(reached)
    return condition


def employee_text(employee_id: InstrumentedAttribute[uuid.UUID]) -> ColumnElement[str]:
    """The names and the code of a record's employee, to find the record by. `employee_id` is its
    column."""
    employee = aliased(Employee)
    words = (employee.full_name_en, employee.full_name_ar, employee.employee_code)
    # On a line each, so a search doesn't match across two of them.
    statement = select(func.concat_ws("\n", *words)).where(employee.id == employee_id)
    return statement.scalar_subquery()


def employed_from(organization_id: uuid.UUID, employee_id: Any, day: date) -> ColumnElement[bool]:
    """The records whose employee works for the organization on `day` or later: whoever has left
    keeps what they were given, but it no longer counts."""
    employed = select(Employee.id).where(
        Employee.organization_id == organization_id,
        or_(Employee.left_on.is_(None), Employee.left_on >= day),
    )
    condition: ColumnElement[bool] = employee_id.in_(employed)
    return condition
