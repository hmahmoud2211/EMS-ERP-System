"""Rounding money to its currency (ACCOUNTING_RULES §9): `Decimal` only, half up, to the currency's
minor units. Quotations and contracts share it."""

from decimal import ROUND_HALF_UP, Decimal
from typing import Final

HUNDRED: Final = Decimal(100)


def rounded(value: Decimal, minor_units: int) -> Decimal:
    return value.quantize(Decimal(1).scaleb(-minor_units), rounding=ROUND_HALF_UP)


def share(amount: Decimal, percent: Decimal, minor_units: int) -> Decimal:
    """`percent` of `amount`, rounded to the currency."""
    return rounded(amount * percent / HUNDRED, minor_units)
