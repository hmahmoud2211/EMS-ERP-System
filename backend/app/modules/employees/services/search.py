"""Employees in global search (D-094): the directory, by name or work email."""

from collections.abc import Sequence
from typing import Final

from sqlalchemy import Select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import Caller
from app.modules.employees.models import Employee
from app.modules.employees.permissions import DIRECTORY_VIEW
from app.modules.employees.repositories.employees import EmployeeRepository
from app.shared.registries import ModuleRegistry
from app.shared.services.scope import OrgScope
from app.shared.services.search import Found, SearchSource


async def _directory(
    session: AsyncSession, _: ModuleRegistry, caller: Caller
) -> Select[Employee] | None:
    grant = await caller.grant_for(DIRECTORY_VIEW)
    if grant is None:
        return None
    scope = OrgScope(caller.organization_id, grant.scope, grant.reach)
    return EmployeeRepository(session, scope).directory()


async def _describe(_: AsyncSession, employees: Sequence[Employee]) -> list[Found]:
    """Their name, over their position or else their department."""
    found = []
    for employee in employees:
        position, department = employee.job_position, employee.department
        titles = (position.title_en, position.title_ar) if position else (None, None)
        names = (department.name_en, department.name_ar)
        subtitle_en, subtitle_ar = titles if any(titles) else names
        found.append(Found(employee.full_name_en, employee.full_name_ar, subtitle_en, subtitle_ar))
    return found


EMPLOYEES: Final = SearchSource(
    "employees.employee",
    "/directory/{id}",
    Employee.id,
    Employee.search_text,
    _directory,
    _describe,
)
