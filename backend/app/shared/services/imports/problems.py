"""What is wrong with a file to import, in words whoever filled it in can act on (D-112)."""

from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Final

from app.core.exceptions import AppError, ErrorCode, ErrorDetail
from app.core.i18n import translate
from app.core.request_context import locale_var

# A file with the wrong column filled in has the same problem in every row.
MAX_ISSUES: Final = 100


class ImportProblem(StrEnum):
    """Of any file. Beside the field codes (API_CONVENTIONS §7), a module's own say what its
    file holds, such as that it has no employees."""

    # Of the whole file.
    NOT_UTF8 = "imports.not_utf8"
    # Of its headings.
    MISSING_COLUMN = "imports.missing_column"
    UNKNOWN_COLUMN = "imports.unknown_column"
    REPEATED_COLUMN = "imports.repeated_column"
    # Of a row.
    UNREADABLE_ROW = "imports.unreadable_row"
    NO_HEADING = "imports.no_heading"
    # Of a cell.
    NOT_A_DATE = "imports.not_a_date"
    NOT_YES_OR_NO = "imports.not_yes_or_no"
    NOT_A_NUMBER = "imports.not_a_number"
    UNKNOWN_CODE = "imports.unknown_code"
    UNKNOWN_NAME = "imports.unknown_name"


# Generic errors whose details say more than they do.
_DETAILED: Final = frozenset({ErrorCode.VALIDATION_ERROR, ErrorCode.DUPLICATE_RECORD})


@dataclass(frozen=True, slots=True)
class Issue:
    # The row of the sheet, where the headings are row 1. None for the whole file.
    line: int | None
    # The heading as the module writes it, or as the file does when it isn't one of them.
    column: str | None
    code: str
    message: str


def _heading(field: str, columns: Mapping[str, str]) -> str:
    """Of one of several in a cell, such as `category_ids.1`, the cell's."""
    return columns.get(field) or columns.get(field.partition(".")[0], field)


@dataclass
class Issues:
    """Those of one row, or of the file when there is no line."""

    line: int | None = None
    found: list[Issue] = field(default_factory=list)

    def add(self, problem: StrEnum, column: str | None = None, **params: Any) -> None:
        self._add(column, problem, translate(f"errors.{problem}", locale_var.get(), params))

    def add_details(self, details: list[ErrorDetail], columns: Mapping[str, str]) -> None:
        for detail in details:
            self._add(_heading(detail.field, columns), detail.code, detail.message)

    def add_error(self, error: AppError, columns: Mapping[str, str]) -> None:
        """What a service refused. A module's own error says what is wrong better than the codes of
        its fields do."""
        if error.code in _DETAILED and error.details:
            self.add_details(error.details, columns)
            return
        message = translate(f"errors.{error.code}", locale_var.get())
        names = [_heading(detail.field, columns) for detail in error.details]
        for name in names or (None,):
            self._add(name, error.code, message)

    def _add(self, column: str | None, code: str, message: str) -> None:
        self.found.append(Issue(self.line, column, str(code), message))

    def __bool__(self) -> bool:
        return bool(self.found)

    def __iter__(self) -> Iterator[Issue]:
        return iter(self.found)
