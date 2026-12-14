"""Query-string parsing against the allowlists (API_CONVENTIONS §5 and §6). No database needed."""

from datetime import UTC, date, datetime
from decimal import Decimal

import pytest

from app.core.exceptions import AppError
from app.shared.services.query import FieldType, FilterField, Operator, QuerySpec, SortField
from tests.shared.query.item_spec import PLAIN_SPEC, parse
from tests.support.models import QueryItem


def rejected(*pairs: tuple[str, str], spec: QuerySpec | None = None) -> list[tuple[str, str]]:
    """The (field, code) details of the 400 invalid_query_parameter error."""
    with pytest.raises(AppError) as caught:
        parse(*pairs, **({"spec": spec} if spec else {}))
    assert (caught.value.code, caught.value.status_code) == ("invalid_query_parameter", 400)
    return [(detail.field, detail.code) for detail in caught.value.details]


def test_defaults() -> None:
    query = parse()
    assert query.limit == 25
    assert [(t.field.name, t.descending) for t in query.sort] == [("created_at", True)]
    assert (query.conditions, query.search, query.include_total, query.after) == (
        (),
        None,
        False,
        None,
    )


@pytest.mark.parametrize("limit", ["0", "101", "-1", "ten", "2.5"])
def test_limit_must_be_between_1_and_100(limit: str) -> None:
    assert rejected(("limit", limit)) == [("limit", "out_of_range")]


def test_limit_of_100_is_allowed() -> None:
    assert parse(("limit", "100")).limit == 100


def test_parses_typed_filters_and_operators() -> None:
    query = parse(
        ("category", "alpha"),
        ("category", "beta"),
        ("priority__gte", "2"),
        ("amount__lt", "100.50"),
        ("due_on__isnull", "false"),
        ("is_active", "true"),
        ("created_at__gte", "2026-12-01T00:00:00Z"),
    )
    parsed = {(c.field.name, c.operator): c.values for c in query.conditions}
    assert parsed == {
        ("category", Operator.EQ): ("alpha", "beta"),
        ("priority", Operator.GTE): (2,),
        ("amount", Operator.LT): (Decimal("100.50"),),
        ("due_on", Operator.ISNULL): (False,),
        ("is_active", Operator.EQ): (True,),
        ("created_at", Operator.GTE): (datetime(2026, 12, 1, tzinfo=UTC),),
    }


@pytest.mark.parametrize(
    ("key", "value", "code"),
    [
        ("priority", "1.5", "invalid_format"),
        ("amount", "1e5", "invalid_format"),
        ("amount", "1,000", "invalid_format"),
        ("due_on", "2026-13-01", "invalid_format"),
        ("created_at__gte", "2026-12-01T00:00:00", "invalid_format"),
        ("id", "not-a-uuid", "invalid_format"),
        ("is_active", "yes", "invalid_format"),
        ("category", "delta", "invalid_choice"),
    ],
)
def test_rejects_values_that_do_not_fit_the_type(key: str, value: str, code: str) -> None:
    assert rejected((key, value)) == [(key, code)]


@pytest.mark.parametrize(
    "key",
    ["colour", "priority__between", "name__gt", "priority__isnull", "is_active__ne", "a__b__c"],
)
def test_rejects_unknown_fields_and_operators(key: str) -> None:
    assert rejected((key, "1")) == [(key, "unknown_field")]


def test_range_operators_take_one_value() -> None:
    assert rejected(("priority__gt", "1"), ("priority__gt", "2")) == [
        ("priority__gt", "invalid_format")
    ]


def test_sort_must_use_allowlisted_fields_once() -> None:
    assert rejected(("sort", "-colour")) == [("sort", "invalid_choice")]
    assert rejected(("sort", "name,-name")) == [("sort", "invalid_choice")]
    sort = parse(("sort", "-priority,due_on")).sort
    assert [(t.field.name, t.descending) for t in sort] == [("priority", True), ("due_on", False)]


def test_search_rules() -> None:
    assert parse(("q", "  chiller ")).search == "chiller"
    assert rejected(("q", "c")) == [("q", "too_short")]
    assert rejected(("q", "x" * 101)) == [("q", "too_long")]
    assert rejected(("q", "chiller"), spec=PLAIN_SPEC) == [("q", "unknown_field")]


def test_include_total_only_where_allowed() -> None:
    assert parse(("include_total", "true")).include_total is True
    assert rejected(("include_total", "true"), spec=PLAIN_SPEC) == [
        ("include_total", "unknown_field")
    ]


def test_reserved_parameters_may_not_repeat() -> None:
    assert rejected(("limit", "5"), ("limit", "6")) == [("limit", "invalid_format")]


def test_reports_every_problem_at_once() -> None:
    details = rejected(("limit", "0"), ("sort", "colour"), ("priority", "x"), ("colour", "red"))
    assert sorted(details) == [
        ("colour", "unknown_field"),
        ("limit", "out_of_range"),
        ("priority", "invalid_format"),
        ("sort", "invalid_choice"),
    ]


def test_spec_declarations_are_validated() -> None:
    name_sort = SortField("name", QueryItem.name, FieldType.STRING)
    with pytest.raises(ValueError, match="default_sort"):
        QuerySpec(tiebreaker=QueryItem.id, default_sort=("colour",), sorts=(name_sort,))
    with pytest.raises(ValueError, match="choices"):
        QuerySpec(
            tiebreaker=QueryItem.id,
            default_sort=("name",),
            sorts=(name_sort,),
            filters=(FilterField("category", QueryItem.category, FieldType.CHOICE),),
        )


def test_isnull_and_dates_parse() -> None:
    query = parse(("due_on", "2027-01-02"), ("due_on__isnull", "true"))
    assert {c.operator: c.values for c in query.conditions} == {
        Operator.EQ: (date(2027, 1, 2),),
        Operator.ISNULL: (True,),
    }
