"""The placement provider `employees` registers for the data scopes (ARCHITECTURE §6.3, D-062).

Keyed by the user account: the placement of the user's current (active or suspended) employee
record in an organization, the employees of their `team` scope, and the accounts within a reach.
Also the membership query: a current employee record makes its account a member (D-072).
"""

import uuid
from typing import Any

from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.modules.employees.enums import CURRENT_STATUSES
from app.modules.employees.models import Employee
from app.modules.employees.repositories.employees import EmployeeRepository
from app.modules.employees.repositories.reach import in_reach
from app.shared.services.placement import Placement
from app.shared.services.scope import DataScope, OrgScope, Reach


def placement_of(employee: Employee) -> Placement:
    """Needs `employee.department` loaded."""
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


def _current() -> Select[Employee]:
    return select(Employee).where(Employee.status.in_(CURRENT_STATUSES))


class EmployeePlacements:
    async def placement(
        self, session: AsyncSession, organization_id: uuid.UUID, user_id: uuid.UUID
    ) -> Placement | None:
        statement = (
            _current()
            .where(Employee.organization_id == organization_id, Employee.user_id == user_id)
            .options(selectinload(Employee.department))
        )
        employee = (await session.execute(statement)).scalar_one_or_none()
        return placement_of(employee) if employee is not None else None

    async def team(self, session: AsyncSession, placement: Placement) -> frozenset[uuid.UUID]:
        scope = OrgScope(placement.organization_id, DataScope.ORGANIZATION)
        members = {placement.employee_id}
        members.update(await EmployeeRepository(session, scope).report_ids(placement.employee_id))
        if placement.is_team_lead and placement.team_id is not None:
            statement = select(Employee.id).where(
                Employee.organization_id == placement.organization_id,
                Employee.team_id == placement.team_id,
                Employee.status.in_(CURRENT_STATUSES),
            )
            members.update((await session.execute(statement)).scalars())
        return frozenset(members)

    def user_ids(self, organization_id: uuid.UUID, reach: Reach) -> Select[Any]:
        return select(Employee.user_id).where(
            Employee.organization_id == organization_id,
            Employee.status.in_(CURRENT_STATUSES),
            Employee.user_id.is_not(None),
            in_reach(reach),
        )


def memberships() -> Select[Any, Any]:
    """`(user_id, organization_id)` of every current employee record linked to an account."""
    return select(
        Employee.user_id.label("user_id"), Employee.organization_id.label("organization_id")
    ).where(Employee.user_id.is_not(None), Employee.status.in_(CURRENT_STATUSES))
