"""Executes a list query with keyset pagination. Used by repositories (Rule §11)."""

from dataclasses import dataclass
from typing import Any, cast

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.shared.services.query.clauses import (
    filter_clause,
    keyset_clause,
    order_by_clauses,
    search_clause,
)
from app.shared.services.query.cursor import encode_cursor
from app.shared.services.query.list_query import ListQuery


@dataclass(frozen=True)
class Page[ItemT]:
    items: list[ItemT]
    limit: int
    has_more: bool
    next_cursor: str | None
    total: int | None = None


def apply_filters[ItemT](statement: Select[ItemT], query: ListQuery) -> Select[ItemT]:
    """Narrows the statement with the client's filters and search. Never widens the scope."""
    for condition in query.conditions:
        statement = statement.where(filter_clause(condition))
    if query.search:
        statement = statement.where(search_clause(query.spec.search_columns, query.search))
    return statement


async def paginate[ItemT](
    session: AsyncSession, statement: Select[ItemT], query: ListQuery
) -> Page[ItemT]:
    """Returns one page of the single ORM entity the statement selects.

    The repository builds `statement` with the organization and data-scope filters already applied,
    so they hold on every page regardless of the cursor (API_CONVENTIONS §5).
    """
    statement = apply_filters(statement, query)
    total = None
    if query.include_total:
        count = select(func.count()).select_from(statement.order_by(None).subquery())
        total = (await session.execute(count)).scalar_one()

    spec = query.spec
    if query.after is not None:
        statement = statement.where(
            keyset_clause(query.sort, spec.tiebreaker, query.tiebreaker_descending, query.after)
        )
    key_columns = [term.field.column for term in query.sort]
    paged: Select[Any] = (
        statement.add_columns(*key_columns, spec.tiebreaker)
        .order_by(*order_by_clauses(query.sort, spec.tiebreaker, query.tiebreaker_descending))
        .limit(query.limit + 1)
    )
    rows = (await session.execute(paged)).all()
    has_more = len(rows) > query.limit
    rows = rows[: query.limit]
    next_cursor = None
    if has_more:
        last = rows[-1]
        next_cursor = encode_cursor(last[1:-1], last[-1], query.fingerprint)
    return Page(
        items=[cast(ItemT, row[0]) for row in rows],
        limit=query.limit,
        has_more=has_more,
        next_cursor=next_cursor,
        total=total,
    )
