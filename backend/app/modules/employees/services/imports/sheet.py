"""A file of employees, as the shared reader reads it (D-112, D-132)."""

from typing import Final

from app.modules.employees.services.imports.columns import (
    CONTRACT_COLUMNS,
    REQUIRED_COLUMNS,
    ImportColumn,
)
from app.modules.employees.services.imports.problems import ImportProblem
from app.shared.services.imports import sheet
from app.shared.services.imports.cells import as_code

# A file is checked and imported while the app waits.
MAX_EMPLOYEES: Final = 500
RULES: Final = sheet.SheetRules(
    ImportColumn,
    REQUIRED_COLUMNS,
    MAX_EMPLOYEES,
    no_rows=ImportProblem.NO_EMPLOYEES,
    too_many_rows=ImportProblem.TOO_MANY_EMPLOYEES,
)

type Row = sheet.Row[ImportColumn]
type Sheet = sheet.Sheet[ImportColumn]


def read_sheet(content: bytes) -> Sheet:
    return sheet.read_sheet(content, RULES)


def code_of(row: Row) -> str | None:
    """The employee's, as it will be stored."""
    code = row.cells.get(ImportColumn.EMPLOYEE_CODE)
    return None if code is None else as_code(code)


def has_contract(row: Row) -> bool:
    return not CONTRACT_COLUMNS.keys().isdisjoint(row.cells)
