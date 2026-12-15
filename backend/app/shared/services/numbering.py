"""Numbered document types and the shape of their numbers (D-029, D-088).

A module declares each kind of document it numbers on `registry.numbering`, with a default format.
`settings` keeps each organization's own format and the counters, and allocates the numbers
(`app.modules.settings.interface.allocate_number`).

A number is the prefix, with its date tokens filled in, then the counter, zero-padded: `REQ-{YYYY}-`
with padding 5 gives `REQ-2026-00042`. The tokens are `{YYYY}` and `{YY}` (the document date's
year), `{MM}` (its month), and `{FY}` (the year in which its fiscal year starts).

A type numbered `by_series` has a counter for each of its series, such as a journal, and the
series' code in the number as `{SERIES}`: `{SERIES}-{FY}-` gives `GEN-2026-00042` (D-095).

The counter restarts each period: never, each calendar year, or each fiscal year. A prefix whose
counter restarts must name the period, or numbers would repeat; so must one with series.
"""

import re
from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from typing import Final

# Plain groups: in a CHECK constraint, SQLAlchemy would read `(?:YYYY` as a `:YYYY` parameter.
PLACEHOLDER_PATTERN: Final = r"\{(YYYY|YY|MM|FY|SERIES)\}"
PREFIX_PATTERN: Final = rf"^([A-Za-z0-9_./-]|{PLACEHOLDER_PATTERN})*$"
PREFIX_MAX_LENGTH: Final = 30
PADDING_RANGE: Final = (1, 12)
CODE_PATTERN: Final = r"^[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*$"
# The counter of a sequence that never restarts.
NO_PERIOD: Final = "all"
SERIES_PLACEHOLDER: Final = "{SERIES}"
# The series of a type that has none.
NO_SERIES: Final = ""
SERIES_MAX_LENGTH: Final = 20
# As a business code (`app.shared.schemas.fields.Code`), or none.
SERIES_PATTERN: Final = r"^([A-Z0-9][A-Z0-9._-]*)?$"


class ResetPolicy(StrEnum):
    NEVER = "never"
    YEARLY = "yearly"
    FISCAL_YEAR = "fiscal_year"


# A prefix whose counter restarts must hold one of these.
PERIOD_TOKENS: Final[dict[ResetPolicy, tuple[str, ...]]] = {
    ResetPolicy.NEVER: (),
    ResetPolicy.YEARLY: ("{YYYY}", "{YY}"),
    ResetPolicy.FISCAL_YEAR: ("{FY}",),
}


class NumberingRegistryError(Exception):
    """A module declared a document type twice, outside its namespace, or with a bad format."""


@dataclass(frozen=True, slots=True)
class NumberFormat:
    prefix: str
    padding: int
    reset: ResetPolicy

    def names_its_period(self) -> bool:
        tokens = PERIOD_TOKENS[self.reset]
        return not tokens or any(token in self.prefix for token in tokens)

    def missing_tokens(self, *, by_series: bool) -> tuple[str, ...]:
        """What the prefix must name, any one of them, for no two numbers to be the same."""
        if by_series and SERIES_PLACEHOLDER not in self.prefix:
            return (SERIES_PLACEHOLDER,)
        return () if self.names_its_period() else PERIOD_TOKENS[self.reset]

    def is_valid(self, *, by_series: bool = False) -> bool:
        low, high = PADDING_RANGE
        return (
            len(self.prefix) <= PREFIX_MAX_LENGTH
            and re.fullmatch(PREFIX_PATTERN, self.prefix) is not None
            and low <= self.padding <= high
            and by_series == (SERIES_PLACEHOLDER in self.prefix)
            and self.names_its_period()
        )


@dataclass(frozen=True, slots=True)
class DocumentType:
    """A kind of numbered document, such as `approvals.request`."""

    code: str
    default: NumberFormat
    # Legally numbered, such as invoices and journal entries (ACCOUNTING_RULES I-10): no number
    # may be skipped, and a numbered document is voided or reversed, never deleted.
    gapless: bool = False
    # Each series counts on its own, such as each journal (ACCOUNTING_RULES I-10).
    by_series: bool = False

    @property
    def module_id(self) -> str:
        return self.code.split(".", 1)[0]


def fiscal_year_start(on: date, start_month: int) -> int:
    """The year in which the fiscal year holding `on` starts."""
    return on.year if on.month >= start_month else on.year - 1


def period_of(reset: ResetPolicy, on: date, fiscal_start_month: int) -> str:
    """The counter a document dated `on` takes its number from."""
    match reset:
        case ResetPolicy.NEVER:
            return NO_PERIOD
        case ResetPolicy.YEARLY:
            return str(on.year)
        case ResetPolicy.FISCAL_YEAR:
            return f"FY{fiscal_year_start(on, fiscal_start_month)}"


def render(
    number_format: NumberFormat,
    value: int,
    on: date,
    fiscal_start_month: int,
    series: str = NO_SERIES,
) -> str:
    """The number `value` of a document dated `on`, as people see it."""
    values = {
        "{YYYY}": f"{on.year:04d}",
        "{YY}": f"{on.year % 100:02d}",
        "{MM}": f"{on.month:02d}",
        "{FY}": f"{fiscal_year_start(on, fiscal_start_month):04d}",
        SERIES_PLACEHOLDER: series,
    }
    prefix = re.sub(PLACEHOLDER_PATTERN, lambda match: values[match.group(0)], number_format.prefix)
    return f"{prefix}{value:0{number_format.padding}d}"


class NumberingRegistry:
    """Every numbered document type the installed modules declare."""

    def __init__(self) -> None:
        self.types: dict[str, DocumentType] = {}

    def add(self, module_id: str, *document_types: DocumentType) -> None:
        for document_type in document_types:
            code = document_type.code
            if re.fullmatch(CODE_PATTERN, code) is None or document_type.module_id != module_id:
                msg = f"Document type {code!r} is outside module {module_id!r}"
                raise NumberingRegistryError(msg)
            if not document_type.default.is_valid(by_series=document_type.by_series):
                msg = f"Document type {code!r} has an invalid default format"
                raise NumberingRegistryError(msg)
            if code in self.types:
                msg = f"Document type {code!r} is already registered"
                raise NumberingRegistryError(msg)
            self.types[code] = document_type
