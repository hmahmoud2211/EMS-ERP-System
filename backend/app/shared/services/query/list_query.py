"""A parsed, validated list request: filters, sort, search, page size, and cursor position."""

import uuid
from dataclasses import dataclass
from typing import Any

from app.shared.services.query.spec import FilterField, Operator, QuerySpec, SortField

DEFAULT_LIMIT = 25
MAX_LIMIT = 100


@dataclass(frozen=True)
class FilterCondition:
    field: FilterField
    operator: Operator
    values: tuple[Any, ...]


@dataclass(frozen=True)
class SortTerm:
    field: SortField
    descending: bool


@dataclass(frozen=True)
class CursorPosition:
    """The sort values and id of the last row on the previous page."""

    values: tuple[Any, ...]
    id: uuid.UUID


@dataclass(frozen=True)
class ListQuery:
    spec: QuerySpec
    conditions: tuple[FilterCondition, ...]
    sort: tuple[SortTerm, ...]
    limit: int
    search: str | None
    include_total: bool
    fingerprint: str
    after: CursorPosition | None = None

    @property
    def tiebreaker_descending(self) -> bool:
        """The id tiebreaker follows the direction of the last sort term."""
        return self.sort[-1].descending
