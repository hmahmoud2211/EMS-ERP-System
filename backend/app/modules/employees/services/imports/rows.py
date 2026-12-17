"""From the rows of the file to the requests that the services take (D-112)."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Final

from pydantic import BaseModel, ValidationError

from app.core.error_handlers import field_detail, schema_details
from app.core.exceptions import FieldErrorCode
from app.modules.employees.exceptions import EmployeesError, employees_error
from app.modules.employees.models import Employee
from app.modules.employees.schemas.employees import EmployeeCreate
from app.modules.employees.schemas.onboarding import FirstContract
from app.modules.employees.services.imports.columns import (
    CONTRACT_COLUMNS,
    EMPLOYEE_COLUMNS,
    MANAGER,
    CellError,
    Column,
    ImportColumn,
    by_field,
)
from app.modules.employees.services.imports.problems import ImportProblem, Issues
from app.modules.employees.services.imports.references import References
from app.modules.employees.services.imports.sheet import Row

EMPLOYEE_FIELDS: Final = by_field({**EMPLOYEE_COLUMNS, ImportColumn.MANAGER: MANAGER})
CONTRACT_FIELDS: Final = by_field(CONTRACT_COLUMNS)


@dataclass
class Entry:
    """A row as it is about to be added. A part that can't be read is None, and has an issue."""

    issues: Issues
    employee: EmployeeCreate | None
    contract: FirstContract | None
    # The manager's code. They may be further down the file.
    manager: str | None


def read_rows(rows: Sequence[Row], references: References) -> list[Entry]:
    """Managers before whoever reports to them."""
    entries: list[Entry] = []
    by_code: dict[str, Entry] = {}
    for row in rows:
        entry = _read(row, references)
        entries.append(entry)
        code = row.code
        if code is None:
            continue
        if code in by_code:
            first = by_code[code].issues.line
            entry.issues.add(ImportProblem.REPEATED_CODE, ImportColumn.EMPLOYEE_CODE, line=first)
            entry.employee = None
        else:
            by_code[code] = entry
    managers = references.get(Employee, {}).keys() | by_code.keys()
    for entry in entries:
        if entry.manager is not None and entry.manager not in managers:
            entry.issues.add(ImportProblem.UNKNOWN_CODE, ImportColumn.MANAGER)
    _cut_loops(by_code)
    return sorted(entries, key=lambda entry: len(_chain(entry, by_code)))


def _read(row: Row, references: References) -> Entry:
    issues = Issues(row.line)
    if not row.cells.keys() & {ImportColumn.FULL_NAME_EN, ImportColumn.FULL_NAME_AR}:
        issues.add(ImportProblem.NO_NAME, ImportColumn.FULL_NAME_EN)
    employee = _part(EmployeeCreate, row, EMPLOYEE_COLUMNS, references, issues)
    contract = None
    if row.has_contract:
        contract = _part(FirstContract, row, CONTRACT_COLUMNS, references, issues)
    manager = row.cells.get(ImportColumn.MANAGER)
    return Entry(issues, employee, contract, MANAGER.read(manager) if manager else None)


def _part[SchemaT: BaseModel](
    schema: type[SchemaT],
    row: Row,
    columns: Mapping[ImportColumn, Column],
    references: References,
    issues: Issues,
) -> SchemaT | None:
    values, unread = {}, set()
    for name, column in columns.items():
        cell = row.cells.get(name)
        if cell is None:
            continue
        try:
            values[column.field] = _value(cell, column, references)
        except CellError as error:
            issues.add(error.problem, name)
            unread.add(column.field)
    try:
        part = schema.model_validate(values)
    except ValidationError as error:
        details = [each for each in schema_details(error) if each.field not in unread]
        issues.add_details(details, by_field(columns))
        return None
    return None if unread else part


def _value(cell: str, column: Column, references: References) -> object:
    value = column.read(cell)
    if column.names is None:
        return value
    record_id = references[column.names].get(value)
    if record_id is None:
        raise CellError(ImportProblem.UNKNOWN_CODE)
    return record_id


def _chain(entry: Entry, by_code: Mapping[str, Entry]) -> dict[str, Entry]:
    """Their managers within the file by code, nearest first. In a loop, until it comes round."""
    chain: dict[str, Entry] = {}
    while (code := entry.manager) is not None and code in by_code and code not in chain:
        chain[code] = entry = by_code[code]
    return chain


def _cut_loops(by_code: Mapping[str, Entry]) -> None:
    looped = [entry for code, entry in by_code.items() if code in _chain(entry, by_code)]
    field = field_detail("manager_employee_id", FieldErrorCode.INVALID_CHOICE)
    for entry in looped:
        error = employees_error(EmployeesError.REPORTING_CYCLE, [field])
        entry.issues.add_error(error, EMPLOYEE_FIELDS)
        entry.manager = None
