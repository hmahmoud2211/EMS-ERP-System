"""The three-way match (D-171, BUSINESS_WORKFLOWS B9): what an invoice bills against what was
ordered and what came. Pure functions.

Only what is billed too high is a problem. A quantity counts with the order's other invoices, and
one that came and went back isn't owed.
"""

import uuid
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from app.modules.procurement.enums import ChargeKind, MatchProblem
from app.shared.services.rounding import HUNDRED

_NOTHING = Decimal(0)


@dataclass(frozen=True, slots=True)
class Tolerances:
    """In percent. Nothing may differ until the organization says so."""

    quantity: Decimal = _NOTHING
    price: Decimal = _NOTHING


@dataclass(frozen=True, slots=True)
class BilledGoods:
    order_line_id: uuid.UUID
    quantity: Decimal
    unit_price: Decimal


@dataclass(frozen=True, slots=True)
class BilledCharge:
    kind: str
    amount: Decimal


@dataclass(frozen=True, slots=True)
class Owed:
    """What the order says of one of its lines."""

    unit_price: Decimal
    received: Decimal
    # By its other invoices.
    billed: Decimal


@dataclass(frozen=True, slots=True)
class OrderFacts:
    lines: Mapping[uuid.UUID, Owed]
    delivery_cost: Decimal
    delivery_billed: Decimal


@dataclass(frozen=True, slots=True)
class Problem:
    problem: MatchProblem
    billed: Decimal | None = None
    expected: Decimal | None = None
    order_line_id: uuid.UUID | None = None

    def kept(self) -> dict[str, Any]:
        """As the invoice keeps it, in JSON."""
        return {
            "problem": self.problem.value,
            "billed": None if self.billed is None else f"{self.billed:f}",
            "expected": None if self.expected is None else f"{self.expected:f}",
            "order_line_id": str(self.order_line_id) if self.order_line_id else None,
        }


def match(
    goods: Sequence[BilledGoods],
    charges: Collection[BilledCharge],
    order: OrderFacts | None,
    tolerances: Tolerances,
) -> list[Problem]:
    if order is None:
        return [Problem(MatchProblem.NO_ORDER)]
    problems = []
    quantities: dict[uuid.UUID, Decimal] = {}
    prices: dict[uuid.UUID, Decimal] = {}
    for each in goods:
        line_id = each.order_line_id
        quantities[line_id] = quantities.get(line_id, _NOTHING) + each.quantity
        prices[line_id] = max(prices.get(line_id, _NOTHING), each.unit_price)
    for line_id, quantity in quantities.items():
        owed = order.lines[line_id]
        billed = owed.billed + quantity
        if _above(billed, owed.received, tolerances.quantity):
            problems.append(Problem(MatchProblem.QUANTITY, billed, owed.received, line_id))
        if _above(prices[line_id], owed.unit_price, tolerances.price):
            problems.append(Problem(MatchProblem.PRICE, prices[line_id], owed.unit_price, line_id))
    of_delivery = [each.amount for each in charges if each.kind == ChargeKind.DELIVERY]
    if of_delivery:
        billed = sum(of_delivery, order.delivery_billed)
        if _above(billed, order.delivery_cost, tolerances.price):
            problems.append(Problem(MatchProblem.DELIVERY, billed, order.delivery_cost))
    others = sum((each.amount for each in charges if each.kind != ChargeKind.DELIVERY), _NOTHING)
    if others:
        problems.append(Problem(MatchProblem.CHARGE, others, _NOTHING))
    return problems


def _above(billed: Decimal, expected: Decimal, tolerance: Decimal) -> bool:
    return billed > expected * (HUNDRED + tolerance) / HUNDRED


def shares(total: Decimal, weights: Sequence[Decimal], minor_units: int) -> list[Decimal]:
    """The total spread by the weights, whose sum is above zero. The shares are rounded, none is
    below zero, and they add up to exactly the total."""
    whole, unit = sum(weights, _NOTHING), Decimal(1).scaleb(-minor_units)
    spread, before, reached = [], _NOTHING, _NOTHING
    for weight in weights:
        reached += weight
        up_to = total if reached == whole else (total * reached / whole).quantize(unit)
        spread.append(up_to - before)
        before = up_to
    return spread
