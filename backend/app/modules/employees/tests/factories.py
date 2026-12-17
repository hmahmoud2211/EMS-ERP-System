"""Synthetic employees for tests (Rule §24: no real personal data)."""

import uuid
from dataclasses import asdict, dataclass, field
from datetime import date
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.employees.enums import EmployeeStatus
from app.modules.employees.models import Employee
from app.modules.organizations.tests.factories import OrgRecords, StructureFactories
from tests.support.factories import Factory

JOINED_ON = date(2026, 1, 4)


class EmployeeFactory(Factory[Employee]):
    """Pass `organization_id`, `branch_id`, and `department_id`, or use `placed_in`."""

    model = Employee

    def defaults(self, sequence: int) -> dict[str, Any]:
        return {
            "employee_code": f"SYN-E{sequence:04d}",
            "full_name_en": f"Synthetic Employee {sequence:03d}",
            "full_name_ar": f"موظف تجريبي {sequence}",
            "work_email": f"employee{sequence}@example.com",
            "joined_on": JOINED_ON,
            "status": EmployeeStatus.ACTIVE.value,
        }

    async def placed_in(
        self, session: AsyncSession, records: OrgRecords, **overrides: Any
    ) -> Employee:
        """An employee in the records' branch, department, team, and position."""
        placement = {
            "organization_id": records.organization_id,
            "branch_id": records.branch_id,
            "department_id": records.department_id,
            "team_id": records.team_id,
            "job_position_id": records.position_id,
        }
        return await self.create(session, **(placement | overrides))


async def suspend(session: AsyncSession, employee_id: uuid.UUID) -> None:
    """Suspends an employee directly, without the employment rules, for other modules' tests."""
    employee = await session.get_one(Employee, employee_id)
    employee.status = EmployeeStatus.SUSPENDED.value
    await session.flush()


async def transfer(session: AsyncSession, employee_id: uuid.UUID, branch_id: uuid.UUID) -> None:
    """Moves an employee to another branch directly, for other modules' tests."""
    employee = await session.get_one(Employee, employee_id)
    employee.branch_id = branch_id
    await session.commit()


async def rename(session: AsyncSession, employee_id: uuid.UUID, **names: str | None) -> None:
    """Sets names, the work email, or the code, or clears the position, for other modules' tests."""
    employee = await session.get_one(Employee, employee_id)
    for column, value in names.items():
        setattr(employee, column, value)
    await session.commit()


async def set_joined_on(session: AsyncSession, employee_id: uuid.UUID, joined_on: date) -> None:
    """Moves the day an employee joined directly, for other modules' tests."""
    employee = await session.get_one(Employee, employee_id)
    employee.joined_on = joined_on
    await session.commit()


@dataclass(frozen=True)
class StaffRecords(OrgRecords):
    """An organization's structure and one active employee in it, with no manager. Ids only."""

    employee_id: uuid.UUID


@dataclass
class StaffFactories(StructureFactories):
    employees: EmployeeFactory = field(default_factory=EmployeeFactory)

    async def organization_with_staff(self, session: AsyncSession) -> StaffRecords:
        structure = await self.organization_with_structure(session)
        employee = await self.employees.placed_in(session, structure)
        records = StaffRecords(**asdict(structure), employee_id=employee.id)
        await session.commit()
        return records
