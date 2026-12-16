"""Opaque cursors: round trips, fingerprints, and tamper rejection. No database needed."""

import base64
import json
import uuid
from collections.abc import Callable
from datetime import UTC, date, datetime
from decimal import Decimal

import pytest
from starlette.datastructures import QueryParams

from app.core.exceptions import AppError
from app.shared.services.query import ListQuery, parse_list_query
from app.shared.services.query.cursor import MAX_CURSOR_LENGTH, decode_cursor, encode_cursor
from tests.shared.query.item_spec import ITEM_SPEC, parse

ROW_ID = uuid.uuid7()


def test_round_trips_every_sort_value_type() -> None:
    query = parse(("sort", "-created_at,amount,due_on,priority,is_active,name"))
    values = (
        datetime(2026, 12, 14, 9, 30, tzinfo=UTC),
        Decimal("1250.5000"),
        None,
        3,
        True,
        "Synthetic item 007",
    )
    cursor = encode_cursor(values, ROW_ID, query.fingerprint)
    position = decode_cursor(cursor, query.sort, query.fingerprint)
    assert (position.values, position.id) == (values, ROW_ID)


def test_a_cursor_from_another_query_is_rejected() -> None:
    first = parse(("category", "alpha"))
    cursor = encode_cursor((datetime(2026, 12, 14, tzinfo=UTC),), ROW_ID, first.fingerprint)
    with pytest.raises(AppError) as caught:
        parse(("category", "beta"), ("cursor", cursor))
    assert caught.value.code == "invalid_cursor"


def test_a_cursor_belongs_to_what_else_the_route_reads() -> None:
    """Such as the date of a board, which is no filter of the list."""

    def of(on: str, *pairs: tuple[str, str]) -> ListQuery:
        return parse_list_query(ITEM_SPEC, QueryParams([("date", on), *pairs]), ("date",))

    first = of("2027-03-07")
    assert first.conditions == ()
    cursor = encode_cursor((datetime(2026, 12, 14, tzinfo=UTC),), ROW_ID, first.fingerprint)
    assert of("2027-03-07", ("cursor", cursor)).after is not None
    with pytest.raises(AppError) as caught:
        of("2027-03-08", ("cursor", cursor))
    assert caught.value.code == "invalid_cursor"


def test_fingerprint_ignores_value_order_but_not_sort_direction() -> None:
    assert (
        parse(("category", "alpha"), ("category", "beta")).fingerprint
        == parse(("category", "beta"), ("category", "alpha")).fingerprint
    )
    assert parse(("sort", "name")).fingerprint != parse(("sort", "-name")).fingerprint


def forge(payload: object) -> str:
    return base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")


def payload(values: list[object], row_id: str = str(ROW_ID)) -> Callable[[str], str]:
    return lambda fingerprint: forge({"v": values, "id": row_id, "f": fingerprint})


# The query sorts by due_on (nullable) then name (not nullable).
TAMPERED: dict[str, Callable[[str], str]] = {
    "not base64": lambda _: "%%%not-base64%%%",
    "not json": lambda _: base64.urlsafe_b64encode(b"not json").decode(),
    "not an object": lambda _: forge(["a", "list"]),
    "wrong value count": payload([]),
    "null for a non-nullable field": payload(["2027-01-01", None]),
    "value of the wrong type": payload(["not-a-date", "x"]),
    "malformed id": payload(["2027-01-01", "x"], row_id="nope"),
    "oversized": lambda _: "A" * (MAX_CURSOR_LENGTH + 1),
}


@pytest.mark.parametrize("make_cursor", TAMPERED.values(), ids=TAMPERED.keys())
def test_tampered_cursors_are_rejected(make_cursor: Callable[[str], str]) -> None:
    sort = ("sort", "due_on,name")
    cursor = make_cursor(parse(sort).fingerprint)
    with pytest.raises(AppError) as caught:
        parse(sort, ("cursor", cursor))
    assert (caught.value.code, caught.value.status_code) == ("invalid_cursor", 400)


def test_a_null_cursor_value_is_valid_for_a_nullable_sort_field() -> None:
    query = parse(("sort", "due_on"))
    cursor = encode_cursor((None,), ROW_ID, query.fingerprint)
    assert decode_cursor(cursor, query.sort, query.fingerprint).values == (None,)
    assert decode_cursor(
        encode_cursor((date(2027, 1, 1),), ROW_ID, query.fingerprint), query.sort, query.fingerprint
    ).values == (date(2027, 1, 1),)
