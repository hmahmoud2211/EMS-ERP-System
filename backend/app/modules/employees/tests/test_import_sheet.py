"""Reading a CSV file of employees: its separator, headings, and rows (D-112, D-132)."""

import pytest

from app.modules.employees.services.imports.columns import ImportColumn
from app.modules.employees.services.imports.problems import ImportProblem
from app.modules.employees.services.imports.sheet import (
    MAX_EMPLOYEES,
    code_of,
    has_contract,
    read_sheet,
)
from app.shared.services.imports.problems import ImportProblem as FileProblem

HEADINGS = "employee_code,branch,department,joined_on"
ROW = "SYN-1,CAI,ENG,2024-05-01"


def _problems(content: str | bytes) -> list[tuple[int | None, str | None, str]]:
    sheet = read_sheet(content.encode() if isinstance(content, str) else content)
    assert not (sheet.issues and sheet.rows)
    return [(issue.line, issue.column, issue.code) for issue in sheet.issues]


@pytest.mark.parametrize("separator", [",", ";", "\t"])
@pytest.mark.parametrize("start", ["", "﻿"], ids=["plain", "with a byte-order mark"])
@pytest.mark.parametrize("end", ["\n", "\r\n"], ids=["unix", "windows"])
def test_reads_whatever_a_spreadsheet_writes(separator: str, start: str, end: str) -> None:
    text = start + end.join([HEADINGS, ROW, ""]).replace(",", separator)
    ((row),) = read_sheet(text.encode()).rows
    assert (row.line, code_of(row), has_contract(row)) == (2, "SYN-1", False)
    assert row.cells == {
        ImportColumn.EMPLOYEE_CODE: "SYN-1",
        ImportColumn.BRANCH: "CAI",
        ImportColumn.DEPARTMENT: "ENG",
        ImportColumn.JOINED_ON: "2024-05-01",
    }


def test_headings_may_be_written_freely() -> None:
    sheet = read_sheet(b"  Joined On ,DEPARTMENT,Branch,Employee-Code\n2024-05-01,ENG,CAI,syn-1\n")
    ((row),) = sheet.rows
    assert code_of(row) == "SYN-1"
    assert row.cells[ImportColumn.JOINED_ON] == "2024-05-01"


def test_the_headings_decide_the_separator() -> None:
    ((row),) = read_sheet(f"{HEADINGS},full_name_en\n{ROW},{'A; ' * 20}\n".encode()).rows
    assert row.cells[ImportColumn.FULL_NAME_EN] == " ".join(["A;"] * 20)


def test_rows_keep_their_number_in_the_sheet() -> None:
    """Blank rows and cells with line breaks count as a spreadsheet counts them."""
    text = (
        f'{HEADINGS},full_name_en\n\n"SYN-1",CAI,ENG,2024-05-01,"Synthetic\n  Person"\n,,,,\n{ROW},'
    )
    first, second = read_sheet(text.encode()).rows
    assert (first.line, second.line) == (3, 5)
    assert first.cells[ImportColumn.FULL_NAME_EN] == "Synthetic Person"
    assert ImportColumn.FULL_NAME_EN not in second.cells


def test_empty_columns_without_a_heading_are_ignored() -> None:
    ((row),) = read_sheet(f"{HEADINGS},,\n{ROW},,\n".encode()).rows
    assert len(row.cells) == 4


@pytest.mark.parametrize(
    ("content", "problems"),
    [
        ("\n", [(1, name, FileProblem.MISSING_COLUMN) for name in HEADINGS.split(",")]),
        ("﻿", [(None, None, ImportProblem.NO_EMPLOYEES)]),
        (f"{HEADINGS}\n,,,\n", [(None, None, ImportProblem.NO_EMPLOYEES)]),
        (f"{HEADINGS}\n".encode() + b"\xe3\xcd\xe3\xcf", [(None, None, FileProblem.NOT_UTF8)]),
        (f'{HEADINGS}\n{ROW}\n"SYN', [(3, None, FileProblem.UNREADABLE_ROW)]),
        (f"{HEADINGS}\n{ROW},left over", [(2, None, FileProblem.NO_HEADING)]),
        (f"{HEADINGS},Salary\n{ROW},1", [(1, "Salary", FileProblem.UNKNOWN_COLUMN)]),
        (f"{HEADINGS},Branch\n{ROW},CAI", [(1, "branch", FileProblem.REPEATED_COLUMN)]),
        (
            "employee_code,branch,department\nS,C,E",
            [(1, "joined_on", FileProblem.MISSING_COLUMN)],
        ),
    ],
)
def test_says_what_is_wrong_with_the_file(
    content: str | bytes, problems: list[tuple[int | None, str | None, str]]
) -> None:
    assert _problems(content) == problems


def test_takes_a_limited_number_of_employees() -> None:
    def content(count: int) -> bytes:
        return "\n".join([HEADINGS, *[ROW] * count]).encode()

    assert len(read_sheet(content(MAX_EMPLOYEES)).rows) == MAX_EMPLOYEES
    assert _problems(content(MAX_EMPLOYEES + 1)) == [(None, None, ImportProblem.TOO_MANY_EMPLOYEES)]
