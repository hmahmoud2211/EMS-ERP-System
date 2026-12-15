"""Keyset pagination and filters against PostgreSQL (API_CONVENTIONS §5 and §6)."""

from datetime import date
from decimal import Decimal
from typing import Any

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.shared.services.query import paginate
from tests.shared.query.item_spec import parse
from tests.support.factories import QueryItemFactory
from tests.support.models import QueryItem

ITEM_COUNT = 23


@pytest.fixture
async def items(db_session: AsyncSession, query_items: QueryItemFactory) -> list[QueryItem]:
    return await query_items.create_batch(db_session, ITEM_COUNT)


def expected_order(items: list[QueryItem], sort: str) -> list[QueryItem]:
    """The documented ordering in Python: each term in turn, nulls last, then the id tiebreaker."""
    terms = [(name.removeprefix("-"), name.startswith("-")) for name in sort.split(",")]
    ordered = sorted(items, key=lambda item: item.id, reverse=terms[-1][1])
    for name, descending in reversed(terms):  # Stable sorts, least significant key first.
        present = [item for item in ordered if getattr(item, name) is not None]
        missing = [item for item in ordered if getattr(item, name) is None]
        ordered = sorted(present, key=lambda item: getattr(item, name), reverse=descending)
        ordered += missing
    return ordered


async def walk_pages(session: AsyncSession, *pairs: tuple[str, str], limit: int) -> list[Any]:
    collected: list[Any] = []
    cursor: str | None = None
    for _ in range(ITEM_COUNT + 1):
        params = [*pairs, ("limit", str(limit)), *([("cursor", cursor)] if cursor else [])]
        page = await paginate(session, select(QueryItem), parse(*params))
        collected.extend(page.items)
        assert len(page.items) <= limit
        if not page.has_more:
            assert page.next_cursor is None
            return collected
        cursor = page.next_cursor
    pytest.fail("pagination did not terminate")


@pytest.mark.parametrize(
    "sort",
    ["-created_at", "priority,-amount", "-due_on", "due_on,name", "is_active,-priority,due_on"],
)
@pytest.mark.parametrize("limit", [1, 4, 25])
async def test_walking_every_page_returns_each_row_once_in_order(
    db_session: AsyncSession, items: list[QueryItem], sort: str, limit: int
) -> None:
    walked = await walk_pages(db_session, ("sort", sort), limit=limit)
    assert [item.id for item in walked] == [item.id for item in expected_order(items, sort)]


async def ids_for(session: AsyncSession, *pairs: tuple[str, str]) -> set[Any]:
    page = await paginate(session, select(QueryItem), parse(*pairs, ("limit", "100")))
    return {item.id for item in page.items}


def ids_where(items: list[QueryItem], predicate: Any) -> set[Any]:
    return {item.id for item in items if predicate(item)}


async def test_filters_match_their_python_equivalents(
    db_session: AsyncSession, items: list[QueryItem]
) -> None:
    cases: list[tuple[list[tuple[str, str]], Any]] = [
        (
            [("category", "alpha"), ("category", "gamma")],
            lambda i: i.category in {"alpha", "gamma"},
        ),
        ([("category__ne", "beta")], lambda i: i.category != "beta"),
        ([("priority__gte", "2")], lambda i: i.priority >= 2),
        ([("amount__lt", "21.0000")], lambda i: i.amount < Decimal("21")),
        ([("due_on__isnull", "true")], lambda i: i.due_on is None),
        ([("due_on__ne", "2027-01-02")], lambda i: i.due_on != date(2027, 1, 2)),
        ([("is_active", "true"), ("priority", "1")], lambda i: i.is_active and i.priority == 1),
        ([("tag", "blue")], lambda i: "blue" in i.tags),
        ([("tag", "red"), ("tag", "blue")], lambda i: bool(i.tags)),
        ([("tag", "green")], lambda _: False),
    ]
    for pairs, predicate in cases:
        assert await ids_for(db_session, *pairs) == ids_where(items, predicate), pairs


async def test_not_equal_keeps_rows_where_the_column_is_null(
    db_session: AsyncSession, items: list[QueryItem]
) -> None:
    found = await ids_for(db_session, ("due_on__ne", "2027-01-02"))
    assert ids_where(items, lambda i: i.due_on is None) <= found


async def test_search_is_case_insensitive_and_treats_wildcards_literally(
    db_session: AsyncSession, query_items: QueryItemFactory
) -> None:
    discount = await query_items.create(db_session, name="Synthetic 50% DISCOUNT pump")
    await query_items.create(db_session, name="Synthetic 500 pumps")
    await query_items.create(db_session, name="Synthetic a_b valve")
    assert await ids_for(db_session, ("q", "50% discount")) == {discount.id}
    assert await ids_for(db_session, ("q", "a_b")) != await ids_for(db_session, ("q", "axb"))


async def test_search_compares_normalized_texts(
    db_session: AsyncSession, query_items: QueryItemFactory
) -> None:
    """The stored name and the term alike (D-094)."""
    station = await query_items.create(db_session, name="مَحطّة أسوان ٢")
    assert await ids_for(db_session, ("q", "محطه اسوان 2")) == {station.id}


async def test_total_counts_the_filtered_rows_only_on_request(
    db_session: AsyncSession, items: list[QueryItem]
) -> None:
    expected = len(ids_where(items, lambda i: i.category == "alpha"))
    with_total = parse(("category", "alpha"), ("include_total", "true"), ("limit", "2"))
    page = await paginate(db_session, select(QueryItem), with_total)
    assert (page.total, len(page.items), page.has_more) == (expected, 2, True)
    assert (await paginate(db_session, select(QueryItem), parse())).total is None


async def test_the_scope_in_the_statement_holds_on_every_page(
    db_session: AsyncSession, items: list[QueryItem]
) -> None:
    """Repository scope filters stay applied on later pages, whatever the cursor says."""
    scoped = select(QueryItem).where(QueryItem.category == "beta")
    query = parse(("limit", "2"), ("sort", "name"))
    first = await paginate(db_session, scoped, query)
    rest = await paginate(
        db_session,
        scoped,
        parse(("limit", "100"), ("sort", "name"), ("cursor", first.next_cursor or "")),
    )
    assert {item.category for item in first.items + rest.items} == {"beta"}
    assert len(first.items + rest.items) == len(ids_where(items, lambda i: i.category == "beta"))
