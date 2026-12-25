"""How a file's cells are read, and which request field each column fills (D-112).

Everything else about a cell, such as a phone number's form, is checked by the same schema as a
request's field, so a file can't bring in what the form would refuse.
"""

import re
import unicodedata
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from typing import Any, Final

from app.shared.services.imports.problems import ImportProblem

_DATE: Final = re.compile(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})")
# Of either keyboard.
_BETWEEN: Final = re.compile(r"[,;،؛]")
_YES: Final = frozenset({"yes", "y", "true", "1", "نعم"})
_NO: Final = frozenset({"no", "n", "false", "0", "لا"})


class CellError(Exception):
    def __init__(self, problem: StrEnum) -> None:
        super().__init__(problem.value)
        self.problem = problem


def digits(cell: str) -> str:
    """With the digits of any keyboard as 0-9."""
    return "".join(str(unicodedata.digit(char, char)) for char in cell)


def read_date(cell: str) -> date:
    """The year first. A spreadsheet writes 3/4/2026 for the third of April in one country and the
    fourth of March in another, so that is refused rather than guessed."""
    match = _DATE.fullmatch(digits(cell))
    try:
        if match is not None:
            year, month, day = (int(part) for part in match.groups())
            return date(year, month, day)
    except ValueError:
        pass
    raise CellError(ImportProblem.NOT_A_DATE)


def read_yes_or_no(cell: str) -> bool:
    word = digits(cell).casefold()
    if word not in _YES | _NO:
        raise CellError(ImportProblem.NOT_YES_OR_NO)
    return word in _YES


def read_whole_number(cell: str) -> int:
    number = digits(cell)
    if not re.fullmatch(r"\d{1,9}", number):
        raise CellError(ImportProblem.NOT_A_NUMBER)
    return int(number)


def as_written(cell: str) -> str:
    return cell


def as_code(cell: str) -> str:
    """Codes are kept in upper case, whatever the file has."""
    return cell.upper()


def as_codes(cell: str) -> list[str]:
    """Several in one cell, separated by commas or semicolons, each once."""
    codes = (as_code(code.strip()) for code in _BETWEEN.split(cell))
    return list(dict.fromkeys(code for code in codes if code))


def as_word(cell: str) -> str:
    """A choice such as a kind, in the lower case the API takes."""
    return cell.casefold()


def as_choice(cell: str) -> str:
    """A choice of several words, such as `spare_part`, written with spaces or dashes too."""
    return "_".join(cell.casefold().replace("-", " ").replace("_", " ").split())


@dataclass(frozen=True, slots=True)
class Column:
    # The request field that its cells fill.
    field: str
    read: Callable[[str], Any] = as_written
    # Whose code, or name, it holds; the field then takes the record's id. When several are read
    # from one cell, the field takes a list of ids.
    names: type[Any] | None = None
    # What is wrong when the organization has no such record.
    unknown: StrEnum = ImportProblem.UNKNOWN_CODE


def by_field[ColumnT: StrEnum](columns: Mapping[ColumnT, Column]) -> dict[str, str]:
    """The column of each request field, to say where a problem is."""
    return {column.field: name.value for name, column in columns.items()}
