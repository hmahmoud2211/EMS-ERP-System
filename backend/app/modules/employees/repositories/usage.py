"""Usage checks that `employees` registers for the organization structure (ARCHITECTURE §6.3).

An organization, branch, department, team, or position stays active while anyone still employed
(active or suspended) is placed in it.
"""

import uuid
from typing import Any

from sqlalchemy import exists, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.employees.enums import CURRENT_STATUSES
from app.modules.employees.models import Employee
from app.modules.organizations.interface import usage
from app.shared.services.usage import UsageCheck


def _current_employees_in(column: Any) -> UsageCheck:
    async def check(
        session: AsyncSession, organization_id: uuid.UUID, record_id: uuid.UUID
    ) -> bool:
        condition = exists().where(
            Employee.organization_id == organization_id,
            column == record_id,
            Employee.status.in_(CURRENT_STATUSES),
        )
        return bool((await session.execute(select(condition))).scalar_one())

    return check


USAGE_CHECKS: dict[str, UsageCheck] = {
    usage.ORGANIZATION: _current_employees_in(Employee.organization_id),
    usage.BRANCH: _current_employees_in(Employee.branch_id),
    usage.DEPARTMENT: _current_employees_in(Employee.department_id),
    usage.TEAM: _current_employees_in(Employee.team_id),
    usage.JOB_POSITION: _current_employees_in(Employee.job_position_id),
}
