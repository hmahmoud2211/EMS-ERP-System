"""Reading a CSV file into rows (D-112).

The separator is whichever the heading row uses: a spreadsheet writes commas in one country and
semicolons in another. Headings may be in any order, and in upper or lower case, with spaces or
dashes for the underscores.
"""

import csv
import io
from collections import Counter
from dataclasses import dataclass
from typing import Final

from app.modules.employees.services.imports.columns import (
    CONTRACT_COLUMNS,
    REQUIRED_COLUMNS,
    ImportColumn,
    as_code,
)
from app.modules.employees.services.imports.problems import ImportProblem, Issues

# A file is checked and imported while the app waits.
MAX_EMPLOYEES: Final = 500
MAX_BYTES: Final = 1024 * 1024
_SEPARATORS: Final = (",", ";", "\t")


@dataclass(frozen=True, slots=True)
class Row:
    line: int
    # Only the columns that have something in this row.
    cells: dict[ImportColumn, str]

    @property
    def code(self) -> str | None:
        """The employee's, as it will be stored."""
        code = self.cells.get(ImportColumn.EMPLOYEE_CODE)
        return None if code is None else as_code(code)

    @property
    def has_contract(self) -> bool:
        return not CONTRACT_COLUMNS.keys().isdisjoint(self.cells)


@dataclass(frozen=True, slots=True)
class Sheet:
    rows: list[Row]
    # With any of these the rows can't be trusted, so there are none.
    issues: Issues


def read_sheet(content: bytes) -> Sheet:
    issues = Issues()
    table = _table(content, issues)
    headings = _headings(table[0], issues) if table else {}
    rows = [] if issues else _rows(table, headings, issues)
    if not issues and not rows:
        issues.add(ImportProblem.NO_EMPLOYEES)
    elif len(rows) > MAX_EMPLOYEES:
        issues.add(ImportProblem.TOO_MANY_EMPLOYEES, max=MAX_EMPLOYEES)
    return Sheet([] if issues else rows, issues)


def _table(content: bytes, issues: Issues) -> list[list[str]]:
    """Every row of the file, blank ones included, so that each keeps its number."""
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        issues.add(ImportProblem.NOT_UTF8)
        return []
    heading = text.partition("\n")[0]
    separator = max(_SEPARATORS, key=heading.count)
    table: list[list[str]] = []
    try:
        for cells in csv.reader(io.StringIO(text, newline=""), delimiter=separator, strict=True):
            table.append([" ".join(cell.split()) for cell in cells])
    except csv.Error:
        row = Issues(len(table) + 1)
        row.add(ImportProblem.UNREADABLE_ROW)
        issues.found.extend(row)
    return table


def _headings(cells: list[str], issues: Issues) -> dict[int, ImportColumn]:
    """Which column is where."""
    row = Issues(1)
    headings: dict[int, ImportColumn] = {}
    for place, cell in enumerate(cells):
        name = "_".join(cell.casefold().replace("-", " ").replace("_", " ").split())
        if name in ImportColumn:
            headings[place] = ImportColumn(name)
        elif name:
            row.add(ImportProblem.UNKNOWN_COLUMN, cell)
    for column, count in Counter(headings.values()).items():
        if count > 1:
            row.add(ImportProblem.REPEATED_COLUMN, column)
    for column in REQUIRED_COLUMNS:
        if column not in headings.values():
            row.add(ImportProblem.MISSING_COLUMN, column)
    issues.found.extend(row)
    return headings


def _rows(table: list[list[str]], headings: dict[int, ImportColumn], issues: Issues) -> list[Row]:
    rows = []
    for line, cells in enumerate(table[1:], start=2):
        filled = {place: cell for place, cell in enumerate(cells) if cell}
        if filled.keys() - headings.keys():
            row = Issues(line)
            row.add(ImportProblem.NO_HEADING)
            issues.found.extend(row)
        elif filled:
            rows.append(Row(line, {headings[place]: cell for place, cell in filled.items()}))
    return rows
