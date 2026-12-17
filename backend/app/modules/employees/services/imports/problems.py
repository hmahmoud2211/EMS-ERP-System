"""What is wrong with a file of employees, in words whoever filled it in can act on (D-112)."""

from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Final

from app.core.exceptions import AppError, ErrorCode, ErrorDetail
from app.core.i18n import translate
from app.core.request_context import locale_var


class ImportProblem(StrEnum):
    """Beside the field codes (API_CONVENTIONS §7) and the module's own error codes."""

    # Of the whole file.
    TOO_LARGE = "employees.import.too_large"
    NOT_UTF8 = "employees.import.not_utf8"
    NO_EMPLOYEES = "employees.import.no_employees"
    TOO_MANY_EMPLOYEES = "employees.import.too_many_employees"
    # Of its headings.
    MISSING_COLUMN = "employees.import.missing_column"
    UNKNOWN_COLUMN = "employees.import.unknown_column"
    REPEATED_COLUMN = "employees.import.repeated_column"
    # Of a row.
    UNREADABLE_ROW = "employees.import.unreadable_row"
    NO_HEADING = "employees.import.no_heading"
    REPEATED_CODE = "employees.import.repeated_code"
    NO_NAME = "employees.import.no_name"
    # Of a cell.
    NOT_A_DATE = "employees.import.not_a_date"
    NOT_YES_OR_NO = "employees.import.not_yes_or_no"
    NOT_A_NUMBER = "employees.import.not_a_number"
    UNKNOWN_CODE = "employees.import.unknown_code"


# Generic errors whose details say more than they do.
_DETAILED: Final = frozenset({ErrorCode.VALIDATION_ERROR, ErrorCode.DUPLICATE_RECORD})


@dataclass(frozen=True, slots=True)
class Issue:
    # The row of the sheet, where the headings are row 1. None for the whole file.
    line: int | None
    # The heading as this module writes it, or as the file does when it isn't one of them.
    column: str | None
    code: str
    message: str


@dataclass
class Issues:
    """Those of one row, or of the file when there is no line."""

    line: int | None = None
    found: list[Issue] = field(default_factory=list)

    def add(self, problem: ImportProblem, column: str | None = None, **params: Any) -> None:
        self._add(column, problem, translate(f"errors.{problem}", locale_var.get(), params))

    def add_details(self, details: list[ErrorDetail], columns: Mapping[str, str]) -> None:
        for detail in details:
            self._add(columns.get(detail.field, detail.field), detail.code, detail.message)

    def add_error(self, error: AppError, columns: Mapping[str, str]) -> None:
        """What a service refused. A module's own error says what is wrong better than the codes of
        its fields do."""
        if error.code in _DETAILED and error.details:
            self.add_details(error.details, columns)
            return
        message = translate(f"errors.{error.code}", locale_var.get())
        names = [columns.get(detail.field, detail.field) for detail in error.details]
        for name in names or (None,):
            self._add(name, error.code, message)

    def _add(self, column: str | None, code: str, message: str) -> None:
        self.found.append(Issue(self.line, column, str(code), message))

    def __bool__(self) -> bool:
        return bool(self.found)

    def __iter__(self) -> Iterator[Issue]:
        return iter(self.found)
