"""Importing employees from a CSV file, with their contracts (Q-013, D-112).

The check adds every row the way the import does, through the same services, and takes it all back
(D-132). The import is all or nothing: with any problem, nothing is written.

Somebody who may add an employee one by one may import them: `employees.create`, and
`employees.contracts.manage` for a file with contracts.
"""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError
from app.core.permissions import AccessContext
from app.integrations.object_storage import ObjectStorage
from app.modules.employees.exceptions import EmployeesError, employees_error
from app.modules.employees.models import Employee
from app.modules.employees.permissions import CONTRACTS_MANAGE, MODULE_ID
from app.modules.employees.services.base import EmployeeServiceBase
from app.modules.employees.services.contracts import ContractService
from app.modules.employees.services.employees import EmployeeService
from app.modules.employees.services.imports.problems import ImportProblem
from app.modules.employees.services.imports.references import find_references
from app.modules.employees.services.imports.rows import (
    CONTRACT_FIELDS,
    EMPLOYEE_FIELDS,
    Entry,
    read_rows,
)
from app.modules.employees.services.imports.sheet import RULES, Row, Sheet, has_contract
from app.shared.models.files import StoredFile
from app.shared.services.files.kinds import CSV, FilePurpose
from app.shared.services.files.reading import done_with
from app.shared.services.imports.problems import MAX_ISSUES, Issue
from app.shared.services.imports.uploads import ImportFile, by_row, read_upload, rehearse

IMPORT: Final = FilePurpose(f"{MODULE_ID}.import", (CSV,))
FILE: Final = ImportFile(IMPORT, RULES, too_large=ImportProblem.TOO_LARGE)


@dataclass(frozen=True, slots=True)
class ImportOutcome:
    employees: int = 0
    contracts: int = 0
    # By row.
    all_issues: list[Issue] = field(default_factory=list)

    @property
    def issue_count(self) -> int:
        return len(self.all_issues)

    @property
    def issues(self) -> list[Issue]:
        return self.all_issues[:MAX_ISSUES]


class EmployeeImportService(EmployeeServiceBase):
    def __init__(
        self, session: AsyncSession, access: AccessContext, storage: ObjectStorage
    ) -> None:
        super().__init__(session, access)
        self.access = access
        self.storage = storage
        self.employees = EmployeeService(session, access)

    async def check(self, file_id: uuid.UUID) -> ImportOutcome:
        _, sheet = await self._read(file_id)
        return await rehearse(self.session, lambda: self._add(sheet))

    async def run(self, file_id: uuid.UUID) -> ImportOutcome:
        file, sheet = await self._read(file_id)
        outcome = await self._add(sheet)
        if outcome.all_issues:
            raise employees_error(EmployeesError.IMPORT_HAS_PROBLEMS)
        done_with(file)
        await self.session.commit()
        return outcome

    async def _read(self, file_id: uuid.UUID) -> tuple[StoredFile, Sheet]:
        uploader = (self.scope.organization_id, self.user_id)
        return await read_upload(self.session, self.storage, uploader, file_id, FILE)

    async def _add(self, sheet: Sheet) -> ImportOutcome:
        """In the caller's transaction."""
        rows = sheet.rows
        if not rows:
            return ImportOutcome(all_issues=list(sheet.issues))
        contracts = await self._contracts(rows)
        references = await find_references(self.session, self.scope.organization_id, rows)
        managers = dict(references.get(Employee, {}))
        entries = read_rows(rows, references)
        for entry in entries:
            added = await self._add_entry(entry, managers, contracts)
            if added is not None:
                managers[added.employee_code] = added.id
        return ImportOutcome(
            employees=len(rows),
            contracts=sum(has_contract(row) for row in rows),
            all_issues=by_row(entry.issues for entry in entries),
        )

    async def _contracts(self, rows: Sequence[Row]) -> ContractService | None:
        if not any(has_contract(row) for row in rows):
            return None
        return ContractService(self.session, await self.access.acting_under(CONTRACTS_MANAGE))

    async def _add_entry(
        self, entry: Entry, managers: dict[str, uuid.UUID], contracts: ContractService | None
    ) -> Employee | None:
        """The employee and their contract, or neither. A manager whose own row has a problem is
        left out, so that it is reported once."""
        if entry.employee is None:
            return None
        manager = {"manager_employee_id": managers.get(entry.manager or "")}
        fields = EMPLOYEE_FIELDS
        try:
            async with self.session.begin_nested():
                employee = await self.employees.add(entry.employee.model_copy(update=manager))
                fields = CONTRACT_FIELDS
                if entry.contract is not None and contracts is not None:
                    terms = entry.contract.model_dump()
                    terms["starts_on"] = terms["starts_on"] or employee.joined_on
                    await contracts.add(employee, terms)
        except AppError as error:
            entry.issues.add_error(error, fields)
            return None
        return employee
