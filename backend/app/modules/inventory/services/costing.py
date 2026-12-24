"""The weighted average cost (Q-002, ACCOUNTING_RULES §12, D-162): one for each product in the whole
organization, whichever warehouse it is in.

What a move is worth is rounded to the currency's minor units, as the ledger of accounts will post
it, so the value in stock is always exactly what came in less what went out. An issue takes its
share of that value, and the last one takes what is left: nothing stays behind without stock.
"""

from decimal import Decimal
from typing import Final

from app.modules.inventory.models import ProductCost
from app.shared.services.rounding import rounded

# Of an average cost, and as many as a stored amount has.
COST_PLACES: Final = 4
# What the columns hold: numeric(18,4) and numeric(19,4).
QUANTITY_LIMIT: Final = Decimal(10**14)
VALUE_LIMIT: Final = Decimal(10**15)


def share_of(value: Decimal, part: Decimal, whole: Decimal, minor_units: int) -> Decimal:
    """The part's share of the value. All of it is exactly the value."""
    return value if part == whole else rounded(value * part / whole, minor_units)


def fits(cost: ProductCost, quantity: Decimal, value: Decimal) -> bool:
    """Whether the totals still fit in their columns with this added."""
    return cost.quantity + quantity < QUANTITY_LIMIT and cost.value + value < VALUE_LIMIT


def add(cost: ProductCost, quantity: Decimal, value: Decimal, minor_units: int) -> Decimal:
    """What comes in moves the average. Returns its variance: where stock was below zero, what
    comes in first covers what went out before it came, and that went out at another cost. The
    difference is no part of what is in stock, or a few items left would carry all of it."""
    variance = Decimal(0)
    if cost.quantity < 0:
        covered = min(quantity, -cost.quantity)
        owed = share_of(-cost.value, covered, -cost.quantity, minor_units)
        variance = share_of(value, covered, quantity, minor_units) - owed
    cost.quantity += quantity
    cost.value += value - variance
    if cost.quantity > 0:
        cost.average_cost = rounded(cost.value / cost.quantity, COST_PLACES)
    return variance


def revalue(cost: ProductCost, value: Decimal) -> None:
    """What is in stock is worth more, or less, and there is as much of it as before."""
    cost.value += value
    cost.average_cost = rounded(cost.value / cost.quantity, COST_PLACES)


def take(cost: ProductCost, quantity: Decimal, minor_units: int) -> Decimal:
    """What goes out leaves the average as it is. Returns what it was worth: its share of what
    there is, and the average for what goes below zero."""
    there = min(quantity, max(cost.quantity, Decimal(0)))
    value = share_of(cost.value, there, cost.quantity, minor_units) if there else Decimal(0)
    value += rounded((quantity - there) * (cost.average_cost or 0), minor_units)
    cost.quantity -= quantity
    cost.value -= value
    return value
