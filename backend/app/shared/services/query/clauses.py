"""SQL clauses for filters, search, ordering, and keyset pagination.

Ordering: each sort term in its own direction, then the id as the final tiebreaker. Nullable sort
columns put nulls last in both directions, and the keyset predicate follows the same rule.
"""

import operator
from collections.abc import Sequence
from typing import Any

from sqlalchemy import ColumnElement, and_, false, func, literal, or_
from sqlalchemy.sql.elements import UnaryExpression

from app.shared.services.query.list_query import CursorPosition, FilterCondition, SortTerm
from app.shared.services.query.spec import Column, FieldType, Operator

_RANGE_COMPARISONS = {
    Operator.GT: operator.gt,
    Operator.GTE: operator.ge,
    Operator.LT: operator.lt,
    Operator.LTE: operator.le,
}


def filter_clause(condition: FilterCondition) -> ColumnElement[bool]:
    column, values = condition.field.column, condition.values
    clause: ColumnElement[bool]
    if condition.field.type is FieldType.STRING_LIST:
        clause = column.overlap(list(values))
    elif condition.operator is Operator.EQ:
        clause = column == values[0] if len(values) == 1 else column.in_(values)
    elif condition.operator is Operator.NE:
        # "Not equal" keeps rows where the column is null, as clients expect.
        excluded = column != values[0] if len(values) == 1 else column.not_in(values)
        clause = or_(column.is_(None), excluded) if condition.field.nullable else excluded
    elif condition.operator is Operator.ISNULL:
        clause = column.is_(None) if values[0] else column.is_not(None)
    else:
        clause = _RANGE_COMPARISONS[condition.operator](column, values[0])
    return clause


def normalized(text: ColumnElement[str] | Column | str) -> ColumnElement[str]:
    """As PostgreSQL's `normalize_search` writes it (D-094): case, Arabic diacritics and tatweel,
    the forms of alef, yaa, and taa marbuta, and Arabic digits make no difference."""
    return func.normalize_search(text)


def containing(text: ColumnElement[str] | Column, part: str) -> ColumnElement[bool]:
    """Whether the normalized text has `part` anywhere. LIKE wildcards match literally, also the
    ones that only normalizing turns into one, such as a full-width percent sign."""
    escaped = func.regexp_replace(normalized(part), r"([\\%_])", r"\\\1", "g")
    return text.like(literal("%").concat(escaped).concat("%"), escape="\\")


def search_clause(columns: Sequence[Column | ColumnElement[str]], term: str) -> ColumnElement[bool]:
    """The term, as a whole, in any of the search columns."""
    return or_(*(containing(normalized(column), term) for column in columns))


def order_by_clauses(
    sort: Sequence[SortTerm], tiebreaker: Column, tiebreaker_descending: bool
) -> list[UnaryExpression[Any]]:
    clauses = []
    for term in sort:
        ordered = term.field.column.desc() if term.descending else term.field.column.asc()
        clauses.append(ordered.nulls_last() if term.field.nullable else ordered)
    clauses.append(tiebreaker.desc() if tiebreaker_descending else tiebreaker.asc())
    return clauses


def _after(column: Column, value: Any, *, descending: bool, nullable: bool) -> ColumnElement[bool]:
    """Rows strictly after `value` in this column's ordering."""
    if value is None:
        return false()  # Nulls sort last: nothing comes after them.
    # A typed bind parameter: SQLAlchemy refuses `column > True` with a bare Python boolean.
    bound = literal(value, column.type)
    beyond = column < bound if descending else column > bound
    return or_(beyond, column.is_(None)) if nullable else beyond


def _equal(column: Column, value: Any) -> ColumnElement[bool]:
    return column.is_(None) if value is None else column == literal(value, column.type)


def keyset_clause(
    sort: Sequence[SortTerm],
    tiebreaker: Column,
    tiebreaker_descending: bool,
    position: CursorPosition,
) -> ColumnElement[bool]:
    """Rows after `position`: (a > va) OR (a = va AND b > vb) OR ... OR (all equal AND id > vid)."""
    keys = [
        (term.field.column, value, term.descending, term.field.nullable)
        for term, value in zip(sort, position.values, strict=True)
    ]
    keys.append((tiebreaker, position.id, tiebreaker_descending, False))
    branches = []
    for index, (column, value, descending, nullable) in enumerate(keys):
        previous_equal = [_equal(prior[0], prior[1]) for prior in keys[:index]]
        after = _after(column, value, descending=descending, nullable=nullable)
        branches.append(and_(*previous_equal, after))
    return or_(*branches)
