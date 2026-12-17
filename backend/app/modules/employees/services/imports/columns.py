"""The columns of a file of employees, and how each cell is read (D-112).

Everything else about a cell, such as a phone number's form, is checked by the same schema as a
request's field, so the file can't bring in what the form would refuse.
"""

import re
import unicodedata
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from typing import Any, Final

from app.modules.employees.models import Employee, EmploymentType
from app.modules.employees.services.imports.problems import ImportProblem
from app.modules.organizations.interface import Branch, Department, JobPosition, Team


class ImportColumn(StrEnum):
    """In the order the app suggests them."""

    EMPLOYEE_CODE = "employee_code"
    FULL_NAME_EN = "full_name_en"
    FULL_NAME_AR = "full_name_ar"
    WORK_EMAIL = "work_email"
    WORK_PHONE = "work_phone"
    BRANCH = "branch"
    DEPARTMENT = "department"
    TEAM = "team"
    JOB_POSITION = "job_position"
    MANAGER = "manager"
    IS_DEPARTMENT_HEAD = "is_department_head"
    IS_TEAM_LEAD = "is_team_lead"
    JOINED_ON = "joined_on"
    EMPLOYMENT_TYPE = "employment_type"
    CONTRACT_REFERENCE = "contract_reference"
    CONTRACT_STARTS_ON = "contract_starts_on"
    CONTRACT_ENDS_ON = "contract_ends_on"
    PROBATION_ENDS_ON = "probation_ends_on"
    NOTICE_DAYS = "notice_days"


# An employee needs these. Without its heading, a column can't have them.
REQUIRED_COLUMNS: Final = (
    ImportColumn.EMPLOYEE_CODE,
    ImportColumn.BRANCH,
    ImportColumn.DEPARTMENT,
    ImportColumn.JOINED_ON,
)

_DATE: Final = re.compile(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})")
_YES: Final = frozenset({"yes", "y", "true", "1", "نعم"})
_NO: Final = frozenset({"no", "n", "false", "0", "لا"})


class CellError(Exception):
    def __init__(self, problem: ImportProblem) -> None:
        super().__init__(problem.value)
        self.problem = problem


def _digits(cell: str) -> str:
    """With the digits of any keyboard as 0-9."""
    return "".join(str(unicodedata.digit(char, char)) for char in cell)


def _date(cell: str) -> date:
    """The year first. A spreadsheet writes 3/4/2026 for the third of April in one country and the
    fourth of March in another, so that is refused rather than guessed."""
    match = _DATE.fullmatch(_digits(cell))
    try:
        if match is not None:
            year, month, day = (int(part) for part in match.groups())
            return date(year, month, day)
    except ValueError:
        pass
    raise CellError(ImportProblem.NOT_A_DATE)


def _yes_or_no(cell: str) -> bool:
    word = _digits(cell).casefold()
    if word not in _YES | _NO:
        raise CellError(ImportProblem.NOT_YES_OR_NO)
    return word in _YES


def _whole_number(cell: str) -> int:
    number = _digits(cell)
    if not re.fullmatch(r"\d{1,9}", number):
        raise CellError(ImportProblem.NOT_A_NUMBER)
    return int(number)


def as_written(cell: str) -> str:
    return cell


def as_code(cell: str) -> str:
    """Codes are kept in upper case, whatever the file has."""
    return cell.upper()


@dataclass(frozen=True, slots=True)
class Column:
    # The request field that its cells fill.
    field: str
    read: Callable[[str], Any] = as_written
    # Whose code it holds; the field then takes the record's id.
    names: type[Any] | None = None


EMPLOYEE_COLUMNS: Final[Mapping[ImportColumn, Column]] = {
    ImportColumn.EMPLOYEE_CODE: Column("employee_code"),
    ImportColumn.FULL_NAME_EN: Column("full_name_en"),
    ImportColumn.FULL_NAME_AR: Column("full_name_ar"),
    ImportColumn.WORK_EMAIL: Column("work_email"),
    ImportColumn.WORK_PHONE: Column("work_phone", _digits),
    ImportColumn.BRANCH: Column("branch_id", as_code, Branch),
    ImportColumn.DEPARTMENT: Column("department_id", as_code, Department),
    ImportColumn.TEAM: Column("team_id", as_code, Team),
    ImportColumn.JOB_POSITION: Column("job_position_id", as_code, JobPosition),
    ImportColumn.IS_DEPARTMENT_HEAD: Column("is_department_head", _yes_or_no),
    ImportColumn.IS_TEAM_LEAD: Column("is_team_lead", _yes_or_no),
    ImportColumn.JOINED_ON: Column("joined_on", _date),
}
# Who may be in the file themselves, so this one is looked up last.
MANAGER: Final = Column("manager_employee_id", as_code, Employee)
# A row with any of these brings a contract too.
CONTRACT_COLUMNS: Final[Mapping[ImportColumn, Column]] = {
    ImportColumn.EMPLOYMENT_TYPE: Column("employment_type_id", as_code, EmploymentType),
    ImportColumn.CONTRACT_REFERENCE: Column("reference"),
    ImportColumn.CONTRACT_STARTS_ON: Column("starts_on", _date),
    ImportColumn.CONTRACT_ENDS_ON: Column("ends_on", _date),
    ImportColumn.PROBATION_ENDS_ON: Column("probation_ends_on", _date),
    ImportColumn.NOTICE_DAYS: Column("notice_days", _whole_number),
}
COLUMNS: Final[Mapping[ImportColumn, Column]] = {
    **EMPLOYEE_COLUMNS,
    ImportColumn.MANAGER: MANAGER,
    **CONTRACT_COLUMNS,
}


def by_field(columns: Mapping[ImportColumn, Column]) -> dict[str, str]:
    """The column of each request field, to say where a problem is."""
    return {column.field: name.value for name, column in columns.items()}
