"""Checks step conditions against an entity type's facts, and evaluates them (D-089).

Evaluation uses three-valued logic: a comparison whose fact is missing, or an amount in another
currency than the condition's, is unknown. `all`, `any`, and `not` combine unknowns as Kleene logic
does, and a step whose condition ends unknown still applies: missing data never skips an approval.
"""

import operator
import uuid
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from typing import Any, Final

from app.core.exceptions import FieldErrorCode
from app.modules.approvals.schemas.conditions import (
    AllOf,
    AnyOf,
    Comparison,
    Condition,
    ConditionOperator,
    NotOf,
)
from app.shared.services.approvables import AMOUNT, CURRENCY, Fact, FactKind

MAX_DEPTH: Final = 4
MAX_COMPARISONS: Final = 20

_ORDERED: Final = frozenset(ConditionOperator) - {ConditionOperator.IN, ConditionOperator.NOT_IN}
_EQUALITY: Final = frozenset(
    {ConditionOperator.EQ, ConditionOperator.NE, ConditionOperator.IN, ConditionOperator.NOT_IN}
)
OPERATORS: Final[dict[FactKind, frozenset[ConditionOperator]]] = {
    FactKind.DECIMAL: _ORDERED,
    FactKind.STRING: _EQUALITY,
    FactKind.CHOICE: _EQUALITY,
    FactKind.UUID: _EQUALITY,
    FactKind.BOOLEAN: frozenset({ConditionOperator.EQ}),
}
_LISTS: Final = frozenset({ConditionOperator.IN, ConditionOperator.NOT_IN})
_COMPARE: Final[dict[ConditionOperator, Callable[[Any, Any], Any]]] = {
    ConditionOperator.EQ: operator.eq,
    ConditionOperator.NE: operator.ne,
    ConditionOperator.GT: operator.gt,
    ConditionOperator.GTE: operator.ge,
    ConditionOperator.LT: operator.lt,
    ConditionOperator.LTE: operator.le,
}


@dataclass(frozen=True)
class Problem:
    """A problem in a condition, at `path` below it (e.g. `all.1.value`)."""

    path: str
    code: FieldErrorCode
    message_key: str
    params: dict[str, Any] = field(default_factory=dict)


def _key(name: str) -> str:
    return f"errors.approvals.condition_{name}"


def problems(condition: Condition, facts: Mapping[str, Fact]) -> list[Problem]:
    """Everything that keeps the condition from fitting the facts, or nothing."""
    found = list(_walk(condition, facts, ""))
    comparisons = sum(1 for _ in _comparisons(condition))
    if comparisons > MAX_COMPARISONS or _depth(condition) > MAX_DEPTH:
        limits = {"comparisons": MAX_COMPARISONS, "depth": MAX_DEPTH}
        found.append(Problem("", FieldErrorCode.OUT_OF_RANGE, _key("too_complex"), limits))
    return found


def _depth(condition: Condition) -> int:
    match condition:
        case AllOf(all_of=items) | AnyOf(any_of=items):
            return 1 + max(_depth(item) for item in items)
        case NotOf(negated=inner):
            return 1 + _depth(inner)
        case _:
            return 1


def _comparisons(condition: Condition) -> Iterator[Comparison]:
    match condition:
        case AllOf(all_of=items) | AnyOf(any_of=items):
            for item in items:
                yield from _comparisons(item)
        case NotOf(negated=inner):
            yield from _comparisons(inner)
        case Comparison():
            yield condition


def _walk(condition: Condition, facts: Mapping[str, Fact], path: str) -> Iterator[Problem]:
    match condition:
        case AllOf(all_of=items):
            for index, item in enumerate(items):
                yield from _walk(item, facts, f"{path}all.{index}.")
        case AnyOf(any_of=items):
            for index, item in enumerate(items):
                yield from _walk(item, facts, f"{path}any.{index}.")
        case NotOf(negated=inner):
            yield from _walk(inner, facts, f"{path}not.")
        case Comparison():
            yield from _check(condition, facts, path)


def _check(comparison: Comparison, facts: Mapping[str, Fact], path: str) -> Iterator[Problem]:
    fact = facts.get(comparison.field)
    params = {"fact": comparison.field}
    if fact is None:
        yield Problem(f"{path}field", FieldErrorCode.INVALID_CHOICE, _key("unknown_fact"), params)
        return
    if comparison.op not in OPERATORS[fact.kind]:
        params["operator"] = comparison.op.value
        yield Problem(f"{path}op", FieldErrorCode.INVALID_CHOICE, _key("operator"), params)
        return
    if (comparison.currency is not None) != (fact.name == AMOUNT):
        yield Problem(f"{path}currency", FieldErrorCode.INVALID_FORMAT, _key("currency"), params)
    if not _value_fits(comparison, fact):
        yield Problem(f"{path}value", FieldErrorCode.INVALID_FORMAT, _key("value"), params)


def _value_fits(comparison: Comparison, fact: Fact) -> bool:
    value = comparison.value
    if fact.kind is FactKind.BOOLEAN:
        return isinstance(value, bool)
    if isinstance(value, bool) or isinstance(value, list) != (comparison.op in _LISTS):
        return False
    values = value if isinstance(value, list) else [value]
    return all(_parses(item, fact) for item in values)


def _parses(value: str, fact: Fact) -> bool:
    if fact.kind is FactKind.CHOICE:
        return value in fact.choices
    try:
        if fact.kind is FactKind.DECIMAL:
            return Decimal(value).is_finite()
        if fact.kind is FactKind.UUID:
            uuid.UUID(value)
    except InvalidOperation, ValueError:
        return False
    return True


def applies(
    stored: dict[str, Any] | None, facts: Mapping[str, Any], kinds: dict[str, FactKind]
) -> bool:
    """Whether a step with this stored condition applies: unless the condition is false."""
    return stored is None or evaluate(stored, facts, kinds) is not False


def evaluate(
    node: dict[str, Any], facts: Mapping[str, Any], kinds: dict[str, FactKind]
) -> bool | None:
    """True, false, or None for unknown."""
    if "all" in node:
        results = [evaluate(item, facts, kinds) for item in node["all"]]
        return False if False in results else (None if None in results else True)
    if "any" in node:
        results = [evaluate(item, facts, kinds) for item in node["any"]]
        return True if True in results else (None if None in results else False)
    if "not" in node:
        inner = evaluate(node["not"], facts, kinds)
        return None if inner is None else not inner
    return _compare(node, facts, kinds)


def _compare(
    node: dict[str, Any], facts: Mapping[str, Any], kinds: dict[str, FactKind]
) -> bool | None:
    name, op, expected = node["field"], ConditionOperator(node["op"]), node["value"]
    kind, actual = kinds.get(name), facts.get(name)
    if kind is None or actual is None:
        return None
    if name == AMOUNT and facts.get(CURRENCY) != node.get("currency"):
        return None
    if op in _LISTS:
        found = _normal(actual, kind) in {_normal(item, kind) for item in expected}
        return found if op is ConditionOperator.IN else not found
    return bool(_COMPARE[op](_normal(actual, kind), _normal(expected, kind)))


def _normal(value: Any, kind: FactKind) -> Any:
    if kind is FactKind.DECIMAL:
        return Decimal(str(value))
    if kind is FactKind.UUID:
        return uuid.UUID(str(value))
    if kind is FactKind.BOOLEAN:
        return bool(value)
    return str(value)
