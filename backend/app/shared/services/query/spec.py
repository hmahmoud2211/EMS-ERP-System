"""Declarative list-endpoint specification: allowlisted filters, sorts, search (API_CONVENTIONS §6).

Each list endpoint declares one QuerySpec. Anything a client sends that the spec doesn't allow is
rejected with 400 invalid_query_parameter, never silently ignored.
"""

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from sqlalchemy import ColumnElement
from sqlalchemy.orm import InstrumentedAttribute


class FieldType(StrEnum):
    STRING = "string"
    INTEGER = "integer"
    DECIMAL = "decimal"
    BOOLEAN = "boolean"
    DATE = "date"
    DATETIME = "datetime"
    UUID = "uuid"
    CHOICE = "choice"
    # An array column of strings, such as tags: matches when any of the values is in it.
    STRING_LIST = "string_list"


class Operator(StrEnum):
    EQ = "eq"
    NE = "ne"
    GT = "gt"
    GTE = "gte"
    LT = "lt"
    LTE = "lte"
    ISNULL = "isnull"


MULTI_VALUE_OPERATORS = frozenset({Operator.EQ, Operator.NE})
_ORDERED = frozenset(
    {Operator.EQ, Operator.NE, Operator.GT, Operator.GTE, Operator.LT, Operator.LTE}
)
_DEFAULT_OPERATORS: dict[FieldType, frozenset[Operator]] = {
    FieldType.STRING: MULTI_VALUE_OPERATORS,
    FieldType.INTEGER: _ORDERED,
    FieldType.DECIMAL: _ORDERED,
    FieldType.BOOLEAN: frozenset({Operator.EQ}),
    FieldType.DATE: _ORDERED,
    FieldType.DATETIME: _ORDERED,
    FieldType.UUID: MULTI_VALUE_OPERATORS,
    FieldType.CHOICE: MULTI_VALUE_OPERATORS,
    FieldType.STRING_LIST: frozenset({Operator.EQ}),
}

type Column = InstrumentedAttribute[Any]


@dataclass(frozen=True)
class FilterField:
    """A filterable field. `isnull` is allowed only on nullable columns."""

    name: str
    column: Column
    type: FieldType
    choices: tuple[str, ...] = ()
    nullable: bool = False
    operators: frozenset[Operator] | None = None

    def allowed_operators(self) -> frozenset[Operator]:
        allowed = self.operators or _DEFAULT_OPERATORS[self.type]
        return allowed | {Operator.ISNULL} if self.nullable else allowed - {Operator.ISNULL}


@dataclass(frozen=True)
class SortField:
    """A sortable field. Nullable columns sort their nulls last in both directions."""

    name: str
    column: Column
    type: FieldType
    nullable: bool = False


@dataclass(frozen=True)
class QuerySpec:
    tiebreaker: Column
    default_sort: tuple[str, ...]
    filters: tuple[FilterField, ...] = ()
    sorts: tuple[SortField, ...] = ()
    # Columns, or text from another table (a correlated subquery).
    search_columns: tuple[Column | ColumnElement[str], ...] = ()
    allow_total: bool = False
    filters_by_name: dict[str, FilterField] = field(init=False, repr=False, compare=False)
    sorts_by_name: dict[str, SortField] = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        filters = {item.name: item for item in self.filters}
        sorts = {item.name: item for item in self.sorts}
        if len(filters) != len(self.filters) or len(sorts) != len(self.sorts):
            msg = "Filter and sort names must be unique"
            raise ValueError(msg)
        for item in self.filters:
            if (item.type is FieldType.CHOICE) != bool(item.choices):
                msg = f"Filter {item.name!r}: choices are required for, and only for, CHOICE fields"
                raise ValueError(msg)
        if not self.default_sort or any(
            name.lstrip("-") not in sorts for name in self.default_sort
        ):
            msg = "default_sort must name declared sort fields"
            raise ValueError(msg)
        object.__setattr__(self, "filters_by_name", filters)
        object.__setattr__(self, "sorts_by_name", sorts)
