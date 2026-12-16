"""Creating, updating, and deleting employee records. HR maintains them directly (D-036).

The reporting line never loops: a new manager may not be the employee or anyone below them.
Reporting-line changes in one organization are serialized, so two concurrent changes can't form a
loop together. Moving someone to another department doesn't change their manager; HR sets both.
"""

import uuid
from collections.abc import Mapping
from datetime import date
from typing import Any, Final

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.employees.exceptions import EmployeesError, employees_error
from app.modules.employees.models import (
    BankAccount,
    Certification,
    EmergencyContact,
    Employee,
    EmployeeSkill,
    Experience,
    PersonalDetails,
    Qualification,
)
from app.modules.employees.schemas.employees import EmployeeCreate, EmployeeUpdate
from app.modules.employees.services.accounts import check_account
from app.modules.employees.services.base import CONSTRAINTS, EmployeeServiceBase
from app.modules.employees.services.files import PHOTO
from app.modules.employees.services.placement import PLACEMENT_FIELDS, check_placement
from app.shared.repositories.records import RecordRepository
from app.shared.services.files.papers import delete_with_papers, take_files
from app.shared.services.integrity import delete_unreferenced, guarded_write
from app.shared.services.query import ListQuery, Page
from app.shared.services.records import ReferenceCheck, apply, ensure_named, merged
from app.shared.services.versioning import ensure_version

NAMES: Final = ("full_name_en", "full_name_ar")
# What goes with an employee's record when it is deleted.
PARTS: Final[tuple[Any, ...]] = (
    PersonalDetails,
    EmergencyContact,
    BankAccount,
    Qualification,
    Certification,
    Experience,
    EmployeeSkill,
)


def _validation_error(field: str, code: FieldErrorCode) -> AppError:
    return AppError(ErrorCode.VALIDATION_ERROR, details=[field_detail(field, code)])


def _check_team_lead(values: Mapping[str, Any]) -> None:
    """A team lead leads their own team, so they need one."""
    if values["is_team_lead"] and values.get("team_id") is None:
        raise _validation_error("team_id", FieldErrorCode.REQUIRED)


def _check_joined_on(joined_on: date, left_on: date | None) -> None:
    if left_on is not None and joined_on > left_on:
        raise _validation_error("joined_on", FieldErrorCode.OUT_OF_RANGE)


class EmployeeService(EmployeeServiceBase):
    async def page(self, query: ListQuery) -> Page[Employee]:
        return await self.repository.page(query)

    async def create(self, payload: EmployeeCreate) -> Employee:
        employee = await self.add(payload)
        return await self._committed(employee.id)

    async def add(self, payload: EmployeeCreate) -> Employee:
        """In the caller's transaction."""
        values = payload.model_dump()
        ensure_named(values, *NAMES)
        _check_team_lead(values)
        await check_placement(self.session, self.scope, values, changed=PLACEMENT_FIELDS)
        await self._check_manager(None, values["manager_employee_id"])
        await check_account(self.session, values["user_id"])
        employee = Employee(id=uuid.uuid7(), organization_id=self.scope.organization_id, **values)
        await self._take_photo(employee, values["photo_file_id"])
        async with guarded_write(self.session, CONSTRAINTS):
            self.session.add(employee)
        return employee

    async def update(self, employee_id: uuid.UUID, payload: EmployeeUpdate) -> Employee:
        employee = await self.get(employee_id)
        ensure_version(employee.version, payload.version)
        changes = payload.changes()
        values = merged(employee, changes, *NAMES, *PLACEMENT_FIELDS, "is_team_lead", "joined_on")
        ensure_named(values, *NAMES)
        _check_team_lead(values)
        _check_joined_on(values["joined_on"], employee.left_on)
        changed = [
            f for f in PLACEMENT_FIELDS if f in changes and changes[f] != getattr(employee, f)
        ]
        if changed:
            await check_placement(self.session, self.scope, values, changed)
        manager_id = changes.get("manager_employee_id", employee.manager_employee_id)
        if manager_id != employee.manager_employee_id:
            await self._check_manager(employee.id, manager_id)
        if changes.get("user_id", employee.user_id) != employee.user_id:
            await check_account(self.session, changes["user_id"])
        if "photo_file_id" in changes:
            await self._take_photo(employee, changes["photo_file_id"])
        async with guarded_write(self.session, CONSTRAINTS):
            apply(employee, changes)
        return await self._committed(employee.id)

    async def delete(self, employee_id: uuid.UUID) -> None:
        """Deletes a record nothing refers to, such as one created by mistake.

        Otherwise the employment is ended instead, which keeps the history. What else HR recorded
        about them is part of the record and goes with it; a contract doesn't.
        """
        employee = await self.get(employee_id)
        for model in PARTS:
            parts: RecordRepository[Any] = RecordRepository(
                self.session, model, employee.organization_id
            )
            for part in await parts.all(model.employee_id == employee_id):
                await delete_with_papers(self.session, part)
        await self._take_photo(employee, None)
        await delete_unreferenced(self.session, employee)
        await self.session.commit()

    async def _take_photo(self, employee: Employee, file_id: uuid.UUID | None) -> None:
        file_ids = [file_id] if file_id is not None else []
        await take_files(
            self.session,
            employee,
            "photo_file_id",
            file_ids,
            purpose=PHOTO,
            uploaded_by=self.user_id,
        )

    async def _check_manager(
        self, employee_id: uuid.UUID | None, manager_id: uuid.UUID | None
    ) -> None:
        """The manager must be active, and not the employee or anyone who reports to them."""
        if manager_id is None:
            return
        await self.repository.lock_reporting_lines()
        checks = ReferenceCheck()
        checks.check("manager_employee_id", await self.repository.get(manager_id))
        checks.raise_if_any()
        if employee_id is not None and (
            manager_id == employee_id
            or employee_id in await self.repository.manager_chain(manager_id)
        ):
            raise employees_error(EmployeesError.REPORTING_CYCLE)
