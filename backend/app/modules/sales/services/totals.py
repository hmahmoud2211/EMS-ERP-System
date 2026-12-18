"""What a revision comes to (D-126, ACCOUNTING_RULES §9): `Decimal` only, each line rounded to the
currency's minor units, half up, and the totals added from the rounded lines.

    subtotal        the lines' amounts
    discount_total  a percentage of the subtotal, or an amount, rounded
    tax_total       the percentage entered, of what is left after the discount, rounded
    total           subtotal - discount_total + tax_total
    margin          (subtotal - discount_total) - cost_total, also as a percentage of the first
"""

from collections.abc import Iterable
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from typing import Final

HUNDRED: Final = Decimal(100)
_PERCENT_PLACES: Final = Decimal("0.01")


def rounded(value: Decimal, minor_units: int) -> Decimal:
    return value.quantize(Decimal(1).scaleb(-minor_units), rounding=ROUND_HALF_UP)


@dataclass(frozen=True, slots=True)
class LineFigures:
    amount: Decimal
    cost_amount: Decimal | None


def line_figures(
    quantity: Decimal, unit_price: Decimal, unit_cost: Decimal | None, minor_units: int
) -> LineFigures:
    cost = None if unit_cost is None else rounded(quantity * unit_cost, minor_units)
    return LineFigures(rounded(quantity * unit_price, minor_units), cost)


@dataclass(frozen=True, slots=True)
class Terms:
    discount_percent: Decimal | None
    discount_amount: Decimal | None
    tax_percent: Decimal | None


@dataclass(frozen=True, slots=True)
class Totals:
    subtotal: Decimal
    discount_total: Decimal
    tax_total: Decimal
    total: Decimal
    cost_total: Decimal
    # Lines without a cost, which the margin leaves out.
    uncosted: int

    @property
    def net(self) -> Decimal:
        """What the customer pays before tax: the value that approvals compare."""
        return self.subtotal - self.discount_total

    @property
    def discount_exceeds(self) -> bool:
        return self.discount_total > self.subtotal

    @property
    def margin(self) -> Decimal:
        return self.net - self.cost_total

    @property
    def margin_percent(self) -> Decimal | None:
        """Of the net value, to two places, or None while there is none."""
        if self.net <= 0:
            return None
        return (self.margin * HUNDRED / self.net).quantize(_PERCENT_PLACES, ROUND_HALF_UP)

    @property
    def discount_share(self) -> Decimal | None:
        """The discount as a percentage of the subtotal, whichever way it was given."""
        if self.subtotal <= 0:
            return None
        return (self.discount_total * HUNDRED / self.subtotal).quantize(
            _PERCENT_PLACES, ROUND_HALF_UP
        )


def totals(lines: Iterable[LineFigures], terms: Terms, minor_units: int) -> Totals:
    subtotal = Decimal(0)
    cost_total = Decimal(0)
    uncosted = 0
    for line in lines:
        subtotal += line.amount
        if line.cost_amount is None:
            uncosted += 1
        else:
            cost_total += line.cost_amount
    if terms.discount_percent is not None:
        discount = rounded(subtotal * terms.discount_percent / HUNDRED, minor_units)
    else:
        discount = rounded(terms.discount_amount or Decimal(0), minor_units)
    taxed = max(subtotal - discount, Decimal(0))
    tax = rounded(taxed * (terms.tax_percent or Decimal(0)) / HUNDRED, minor_units)
    return Totals(
        subtotal=subtotal,
        discount_total=discount,
        tax_total=tax,
        total=subtotal - discount + tax,
        cost_total=cost_total,
        uncosted=uncosted,
    )
