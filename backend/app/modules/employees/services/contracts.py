"""Employment contracts (D-100).

An employee's contracts never overlap: to change the terms, the one in force is ended and the next
one starts after it. None outlasts the employment: ending it ends the contract too.

Changes to one employee's contracts wait for each other, and for the end of the employment, on the
employee's row.
"""

import uuid
from collections.abc import Collection, Mapping
from datetime import date
from typing import Any, Final

from sqlalchemy import ColumnElement, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.core.permissions import AccessContext
from app.modules.employees.exceptions import EmployeesError, employees_error
from app.modules.employees.models import Employee, EmploymentContract, EmploymentType
from app.modules.employees.models.contracts import earliest
from app.modules.employees.schemas.contracts import ContractCreate, ContractUpdate
from app.modules.employees.services.base import EmployeeServiceBase
from app.modules.employees.services.files import PAPER
from app.modules.employees.services.own import OwnRecord
from app.shared.repositories.records import RecordRepository
from app.shared.services.files.papers import delete_with_papers, take_files
from app.shared.services.records import ReferenceCheck, apply, found, merged
from app.shared.services.versioning import ensure_version

# What the rules look at: a change to the others can't break one.
_RULED: Final = ("employment_type_id", "starts_on", "ends_on", "ended_on", "probation_ends_on")


def contracts_of(
    session: AsyncSession, organization_id: uuid.UUID
) -> RecordRepository[EmploymentContract]:
    loaded = (
        selectinload(EmploymentContract.employment_type),
        selectinload(EmploymentContract.files),
    )
    return RecordRepository(session, EmploymentContract, organization_id, *loaded)


async def end_contracts(session: AsyncSession, employee: Employee, left_on: date) -> None:
    """The contract in force on the employee's last day ends that day, whatever was agreed. `409`
    while a later one waits: it would be for someone who has left."""
    contracts = contracts_of(session, employee.organization_id)
    for contract in await contracts.all(EmploymentContract.employee_id == employee.id):
        if contract.starts_on > left_on:
            raise employees_error(EmployeesError.HAS_LATER_CONTRACT)
        if contract.last_day is None or contract.last_day > left_on:
            contract.ended_on = left_on


class ContractService(EmployeeServiceBase):
    def __init__(self, session: AsyncSession, access: AccessContext | OwnRecord) -> None:
        super().__init__(session, access)
        organization_id = self.scope.organization_id
        self.contracts = contracts_of(session, organization_id)
        self.types = RecordRepository(session, EmploymentType, organization_id)

    async def of(self, employee_id: uuid.UUID) -> list[EmploymentContract]:
        await self.ensure_reached(employee_id)
        latest_first = (EmploymentContract.starts_on.desc(),)
        contracts = await self.contracts.all(
            EmploymentContract.employee_id == employee_id, order_by=latest_first
        )
        return list(contracts)

    async def contract(self, employee_id: uuid.UUID, contract_id: uuid.UUID) -> EmploymentContract:
        await self.ensure_reached(employee_id)
        return await self._contract(employee_id, contract_id)

    async def create(self, employee_id: uuid.UUID, payload: ContractCreate) -> EmploymentContract:
        employee = await self.lock(employee_id)
        contract = await self.add(employee, payload.model_dump())
        return await self._saved(contract)

    async def add(self, employee: Employee, values: Mapping[str, Any]) -> EmploymentContract:
        """In the caller's transaction."""
        contract_id = uuid.uuid7()
        ruled = {name: values.get(name) for name in _RULED}
        await self._check(employee, contract_id, ruled, changed=_RULED)
        contract = EmploymentContract(
            id=contract_id,
            organization_id=employee.organization_id,
            employee_id=employee.id,
        )
        await self._write(contract, values)
        return contract

    async def update(
        self, employee_id: uuid.UUID, contract_id: uuid.UUID, payload: ContractUpdate
    ) -> EmploymentContract:
        employee = await self.lock(employee_id)
        contract = await self._contract(employee_id, contract_id)
        ensure_version(contract.version, payload.version)
        changes = payload.changes()
        changed = [f for f in _RULED if f in changes and changes[f] != getattr(contract, f)]
        if changed:
            values = merged(contract, changes, *_RULED)
            await self._check(employee, contract_id, values, changed)
        await self._write(contract, changes)
        return await self._saved(contract)

    async def delete(self, employee_id: uuid.UUID, contract_id: uuid.UUID) -> None:
        """For one entered by mistake. One that has ended is kept, with the day it ended."""
        await self.lock(employee_id)
        await delete_with_papers(self.session, await self._contract(employee_id, contract_id))
        await self.session.commit()

    async def _write(self, contract: EmploymentContract, changes: Mapping[str, Any]) -> None:
        if "file_ids" in changes:
            await take_files(
                self.session,
                contract,
                "file_ids",
                changes["file_ids"],
                purpose=PAPER,
                uploaded_by=self.user_id,
            )
        apply(contract, changes)
        self.session.add(contract)

    async def _check(
        self,
        employee: Employee,
        contract_id: uuid.UUID,
        values: Mapping[str, Any],
        changed: Collection[str],
    ) -> None:
        _check_dates(values)
        await self._check_type(values, changed)
        first: date = values["starts_on"]
        last = earliest(values["ends_on"], values["ended_on"])
        if employee.left_on is not None and (last is None or last > employee.left_on):
            raise employees_error(EmployeesError.CONTRACT_OUTLASTS_EMPLOYMENT)
        if await self.contracts.any(
            EmploymentContract.employee_id == employee.id,
            EmploymentContract.id != contract_id,
            _in_force_between(first, last),
        ):
            raise employees_error(EmployeesError.CONTRACT_OVERLAP)

    async def _check_type(self, values: Mapping[str, Any], changed: Collection[str]) -> None:
        """A newly chosen type is active, and has the end date it requires."""
        if not {"employment_type_id", "ends_on"} & set(changed):
            return
        record = await self.types.get(values["employment_type_id"])
        if "employment_type_id" in changed:
            checks = ReferenceCheck()
            checks.check("employment_type_id", record)
            checks.raise_if_any()
        if found(record).requires_end_date and values["ends_on"] is None:
            detail = field_detail("ends_on", FieldErrorCode.REQUIRED)
            raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])

    async def _contract(self, employee_id: uuid.UUID, contract_id: uuid.UUID) -> EmploymentContract:
        of_employee = EmploymentContract.employee_id == employee_id
        return found(await self.contracts.one(EmploymentContract.id == contract_id, of_employee))

    async def _saved(self, contract: EmploymentContract) -> EmploymentContract:
        contract_id = contract.id
        await self.session.commit()
        return found(await self.contracts.get(contract_id))


def _check_dates(values: Mapping[str, Any]) -> None:
    starts_on, ends_on = values["starts_on"], values["ends_on"]
    details = [
        field_detail(field, FieldErrorCode.OUT_OF_RANGE)
        for field, latest in (
            ("ends_on", None),
            ("ended_on", ends_on),
            ("probation_ends_on", ends_on),
        )
        if (day := values[field]) is not None
        and (day < starts_on or (latest is not None and day > latest))
    ]
    if details:
        raise AppError(ErrorCode.VALIDATION_ERROR, details=details)


def _in_force_between(first: date, last: date | None) -> ColumnElement[bool]:
    """Contracts in force on any of these days. No last day: from the first one on."""
    last_day = EmploymentContract.last_day
    started = or_(last_day.is_(None), last_day >= first)
    return started if last is None else started & (EmploymentContract.starts_on <= last)
