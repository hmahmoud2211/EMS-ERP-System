"""Reading a CSV file into rows (D-112).

The separator is whichever the heading row uses: a spreadsheet writes commas in one country and
semicolons in another. Headings may be in any order, and in upper or lower case, with spaces or
dashes for the underscores.
"""

import csv
import io
from collections import Counter
from dataclasses import dataclass
from enum import StrEnum
from typing import Final

from app.shared.services.imports.problems import ImportProblem, Issues

# A file is checked and imported while the app waits.
MAX_BYTES: Final = 1024 * 1024
_SEPARATORS: Final = (",", ";", "\t")


@dataclass(frozen=True, slots=True)
class SheetRules[ColumnT: StrEnum]:
    """What a module's file holds."""

    columns: type[ColumnT]
    # A record needs these. Without its heading, a column can't have them.
    required: tuple[ColumnT, ...]
    max_rows: int
    # In the module's own words, which say what the rows are, such as employees.
    no_rows: StrEnum
    too_many_rows: StrEnum


@dataclass(frozen=True, slots=True)
class Row[ColumnT: StrEnum]:
    line: int
    # Only the columns that have something in this row.
    cells: dict[ColumnT, str]


@dataclass(frozen=True, slots=True)
class Sheet[ColumnT: StrEnum]:
    rows: list[Row[ColumnT]]
    # With any of these the rows can't be trusted, so there are none.
    issues: Issues


def read_sheet[ColumnT: StrEnum](content: bytes, rules: SheetRules[ColumnT]) -> Sheet[ColumnT]:
    issues = Issues()
    table = _table(content, issues)
    headings = _headings(table[0], rules, issues) if table else {}
    rows = [] if issues else _rows(table, headings, issues)
    if not issues and not rows:
        issues.add(rules.no_rows)
    elif len(rows) > rules.max_rows:
        issues.add(rules.too_many_rows, max=rules.max_rows)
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


def _headings[ColumnT: StrEnum](
    cells: list[str], rules: SheetRules[ColumnT], issues: Issues
) -> dict[int, ColumnT]:
    """Which column is where."""
    row = Issues(1)
    headings: dict[int, ColumnT] = {}
    for place, cell in enumerate(cells):
        name = "_".join(cell.casefold().replace("-", " ").replace("_", " ").split())
        if name in rules.columns:
            headings[place] = rules.columns(name)
        elif name:
            row.add(ImportProblem.UNKNOWN_COLUMN, cell)
    for column, count in Counter(headings.values()).items():
        if count > 1:
            row.add(ImportProblem.REPEATED_COLUMN, column)
    for column in rules.required:
        if column not in headings.values():
            row.add(ImportProblem.MISSING_COLUMN, column)
    issues.found.extend(row)
    return headings


def _rows[ColumnT: StrEnum](
    table: list[list[str]], headings: dict[int, ColumnT], issues: Issues
) -> list[Row[ColumnT]]:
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
