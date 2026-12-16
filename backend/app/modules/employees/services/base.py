"""What the employee services share: the scope, lookups, and the transaction (Rule §11)."""

import uuid
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, ErrorCode
from app.core.permissions import AccessContext
from app.modules.employees.models import Employee
from app.modules.employees.repositories.employees import EmployeeRepository
from app.modules.employees.services.own import OwnRecord
from app.shared.services.records import found, record_scope

# Constraint name -> request field, for violations reported by the database.
CONSTRAINTS: Final = {
    "uq_employees_employee_code": "employee_code",
    "uq_employees_department_head": "is_department_head",
    "uq_employees_team_lead": "is_team_lead",
    "fk_employees_organization_id_branch_id_branches": "branch_id",
    "fk_employees_organization_id_department_id_departments": "department_id",
    "fk_employees_organization_id_team_id_teams": "team_id",
    "fk_employees_organization_id_job_position_id_job_positions": "job_position_id",
    "fk_employees_organization_id_manager_employee_id_employees": "manager_employee_id",
    "uq_employees_organization_id_user_id": "user_id",
    "fk_employees_user_id_users": "user_id",
    "fk_employee_personal_details_nationality_code_countries": "nationality_code",
}


class EmployeeServiceBase:
    def __init__(self, session: AsyncSession, access: AccessContext | OwnRecord) -> None:
        self.session = session
        self.scope = access.scope if isinstance(access, OwnRecord) else record_scope(access)
        self.user_id = access.principal.user_id
        self.repository = EmployeeRepository(session, self.scope)

    async def get(self, employee_id: uuid.UUID) -> Employee:
        return found(await self.repository.get(employee_id))

    async def ensure_reached(self, employee_id: uuid.UUID) -> None:
        """For reading what belongs to the employee: `404` when the caller can't reach them."""
        if not await self.repository.reaches(employee_id):
            raise AppError(ErrorCode.NOT_FOUND)

    async def lock(self, employee_id: uuid.UUID) -> Employee:
        """For changing what belongs to the employee: one change at a time."""
        return found(await self.repository.lock(employee_id))

    async def _committed(self, employee_id: uuid.UUID) -> Employee:
        await self.session.commit()
        return await self.get(employee_id)
