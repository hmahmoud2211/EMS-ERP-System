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


def add(cost: ProductCost, quantity: Decimal, value: Decimal) -> None:
    """What comes in moves the average."""
    cost.quantity += quantity
    cost.value += value
    cost.average_cost = rounded(cost.value / cost.quantity, COST_PLACES)


def take(cost: ProductCost, quantity: Decimal, minor_units: int) -> Decimal:
    """What goes out leaves the average as it is. Returns what it was worth."""
    value = share_of(cost.value, quantity, cost.quantity, minor_units)
    cost.quantity -= quantity
    cost.value -= value
    return value
