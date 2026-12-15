"""The condition language: what fits an entity type's facts, and how it evaluates (D-089)."""

from decimal import Decimal
from typing import Any

import pytest
from pydantic import TypeAdapter, ValidationError

from app.core.exceptions import FieldErrorCode
from app.modules.approvals.schemas.conditions import Condition
from app.modules.approvals.services.conditions import applies, evaluate, problems
from app.shared.services.approvables import BUILT_IN_FACTS, Fact, FactKind

CONDITION: TypeAdapter[Condition] = TypeAdapter(Condition)
FACTS = {
    fact.name: fact
    for fact in (
        *BUILT_IN_FACTS,
        Fact("category", FactKind.CHOICE, ("it", "travel")),
        Fact("urgent", FactKind.BOOLEAN),
        Fact("site", FactKind.STRING),
    )
}
KINDS = {name: fact.kind for name, fact in FACTS.items()}
DEPARTMENT = "0193d1c2-0000-7000-8000-000000000001"


def _problems(raw: dict[str, Any]) -> set[tuple[str, FieldErrorCode, str]]:
    found = problems(CONDITION.validate_python(raw), FACTS)
    return {(p.path, p.code, p.message_key.removeprefix("errors.approvals.")) for p in found}


def _amount(op: str, value: str, currency: str = "EGP") -> dict[str, Any]:
    return {"field": "amount", "op": op, "value": value, "currency": currency}


@pytest.mark.parametrize(
    "raw",
    [
        _amount("gte", "50000"),
        {"field": "category", "op": "in", "value": ["it", "travel"]},
        {"field": "urgent", "op": "eq", "value": True},
        {"field": "requester_department_id", "op": "not_in", "value": [DEPARTMENT]},
        {"field": "currency_code", "op": "eq", "value": "USD"},
        {"field": "site", "op": "ne", "value": "Synthetic site"},
        {
            "all": [
                _amount("lt", "1000.50"),
                {"not": {"field": "urgent", "op": "eq", "value": True}},
            ]
        },
    ],
)
def test_conditions_that_fit_the_facts(raw: dict[str, Any]) -> None:
    assert _problems(raw) == set()


def test_a_condition_is_stored_as_it_was_written() -> None:
    raw = {"any": [_amount("gt", "10"), {"not": {"field": "urgent", "op": "eq", "value": False}}]}
    dumped = CONDITION.dump_python(CONDITION.validate_python(raw), by_alias=True, exclude_none=True)
    assert dumped == raw


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (
            {"field": "colour", "op": "eq", "value": "red"},
            ("field", FieldErrorCode.INVALID_CHOICE, "condition_unknown_fact"),
        ),
        (
            {"field": "category", "op": "gt", "value": "it"},
            ("op", FieldErrorCode.INVALID_CHOICE, "condition_operator"),
        ),
        (
            {"field": "urgent", "op": "ne", "value": True},
            ("op", FieldErrorCode.INVALID_CHOICE, "condition_operator"),
        ),
        (
            {"field": "amount", "op": "gt", "value": "10"},
            ("currency", FieldErrorCode.INVALID_FORMAT, "condition_currency"),
        ),
        (
            {"field": "site", "op": "eq", "value": "x", "currency": "EGP"},
            ("currency", FieldErrorCode.INVALID_FORMAT, "condition_currency"),
        ),
        (_amount("gt", "ten"), ("value", FieldErrorCode.INVALID_FORMAT, "condition_value")),
        (_amount("gt", "NaN"), ("value", FieldErrorCode.INVALID_FORMAT, "condition_value")),
        (
            {"field": "category", "op": "eq", "value": "food"},
            ("value", FieldErrorCode.INVALID_FORMAT, "condition_value"),
        ),
        (
            {"field": "category", "op": "in", "value": "it"},
            ("value", FieldErrorCode.INVALID_FORMAT, "condition_value"),
        ),
        (
            {"field": "category", "op": "eq", "value": ["it"]},
            ("value", FieldErrorCode.INVALID_FORMAT, "condition_value"),
        ),
        (
            {"field": "urgent", "op": "eq", "value": "true"},
            ("value", FieldErrorCode.INVALID_FORMAT, "condition_value"),
        ),
        (
            {"field": "site", "op": "eq", "value": True},
            ("value", FieldErrorCode.INVALID_FORMAT, "condition_value"),
        ),
        (
            {"field": "requester_branch_id", "op": "eq", "value": "not-an-id"},
            ("value", FieldErrorCode.INVALID_FORMAT, "condition_value"),
        ),
    ],
)
def test_conditions_that_do_not_fit(
    raw: dict[str, Any], expected: tuple[str, FieldErrorCode, str]
) -> None:
    assert _problems(raw) == {expected}


def test_a_problem_is_reported_where_it_is() -> None:
    raw = {"all": [_amount("gt", "1"), {"not": {"field": "colour", "op": "eq", "value": "red"}}]}
    assert _problems(raw) == {
        ("all.1.not.field", FieldErrorCode.INVALID_CHOICE, "condition_unknown_fact")
    }


def test_a_condition_too_deep_is_refused() -> None:
    """Four levels at most, counting the comparison."""
    raw: dict[str, Any] = {"field": "urgent", "op": "eq", "value": True}
    for _ in range(3):
        raw = {"not": raw}
    assert _problems(raw) == set()
    assert _problems({"not": raw}) == {("", FieldErrorCode.OUT_OF_RANGE, "condition_too_complex")}


def test_a_condition_with_too_many_comparisons_is_refused() -> None:
    ten = [_amount("gt", str(n)) for n in range(10)]
    assert _problems({"all": [{"all": ten}, {"all": ten}]}) == set()
    assert _problems({"all": [{"all": ten}, {"all": ten}, {"all": ten[:1]}]}) == {
        ("", FieldErrorCode.OUT_OF_RANGE, "condition_too_complex")
    }


@pytest.mark.parametrize(
    "raw",
    [
        {"all": []},
        {"any": [_amount("gt", "1")] * 11},
        {"field": "category", "op": "in", "value": ["it"] * 51},
        {"field": "site", "op": "eq", "value": "x" * 101},
        {"field": "amount", "op": "gt", "value": "1", "currency": "egp"},
        {"field": "Amount", "op": "gt", "value": "1"},
        {"field": "amount", "op": "between", "value": "1"},
        {"field": "amount", "op": "gt", "value": "1", "extra": 1},
        {"all": [_amount("gt", "1")], "any": [_amount("gt", "1")]},
        {"field": "amount", "op": "gt", "value": 5},
    ],
)
def test_malformed_conditions_are_refused_by_the_schema(raw: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        CONDITION.validate_python(raw)


def _facts(**values: Any) -> dict[str, Any]:
    return {"amount": Decimal("60000.00"), "currency_code": "EGP", **values}


@pytest.mark.parametrize(
    ("raw", "facts", "expected"),
    [
        (_amount("gte", "50000"), _facts(), True),
        (_amount("gte", "60000"), _facts(), True),
        (_amount("gt", "60000"), _facts(), False),
        (_amount("lt", "60000.01"), _facts(), True),
        (_amount("lte", "59999.99"), _facts(), False),
        (_amount("eq", "60000"), _facts(), True),
        (_amount("ne", "60000"), _facts(), False),
        (_amount("gte", "50000", "USD"), _facts(), None),
        (_amount("gte", "50000"), {}, None),
        ({"field": "category", "op": "in", "value": ["it"]}, _facts(category="it"), True),
        ({"field": "category", "op": "not_in", "value": ["it"]}, _facts(category="it"), False),
        ({"field": "category", "op": "eq", "value": "travel"}, _facts(category=None), None),
        ({"field": "urgent", "op": "eq", "value": False}, _facts(urgent=False), True),
        ({"field": "urgent", "op": "eq", "value": True}, _facts(), None),
        (
            {"field": "requester_department_id", "op": "in", "value": [DEPARTMENT.upper()]},
            _facts(requester_department_id=DEPARTMENT),
            True,
        ),
    ],
)
def test_comparisons(raw: dict[str, Any], facts: dict[str, Any], expected: bool | None) -> None:
    assert evaluate(raw, facts, KINDS) is expected


TRUE = {"field": "urgent", "op": "eq", "value": True}
FALSE = {"field": "urgent", "op": "eq", "value": False}
UNKNOWN = {"field": "category", "op": "eq", "value": "it"}


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ({"all": [TRUE, TRUE]}, True),
        ({"all": [TRUE, FALSE]}, False),
        ({"all": [TRUE, UNKNOWN]}, None),
        ({"all": [FALSE, UNKNOWN]}, False),
        ({"any": [FALSE, FALSE]}, False),
        ({"any": [FALSE, UNKNOWN]}, None),
        ({"any": [TRUE, UNKNOWN]}, True),
        ({"not": TRUE}, False),
        ({"not": FALSE}, True),
        ({"not": UNKNOWN}, None),
    ],
)
def test_combinations_follow_three_valued_logic(raw: dict[str, Any], expected: bool | None) -> None:
    assert evaluate(raw, {"urgent": True}, KINDS) is expected


@pytest.mark.parametrize(
    ("raw", "expected"), [(None, True), (TRUE, True), (FALSE, False), (UNKNOWN, True)]
)
def test_a_step_applies_unless_its_condition_is_false(
    raw: dict[str, Any] | None, expected: bool
) -> None:
    assert applies(raw, {"urgent": True}, KINDS) is expected


def test_a_fact_the_type_no_longer_declares_is_unknown() -> None:
    assert evaluate({"field": "site", "op": "eq", "value": "x"}, {"site": "x"}, {}) is None
