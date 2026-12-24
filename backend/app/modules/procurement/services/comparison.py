"""Suppliers' quotations side by side (D-168, BUSINESS_WORKFLOWS B5). Pure functions.

Amounts are compared in one currency: the one that all of them quote in, or the base currency. While
a currency has no rate that day, nobody is called the lowest: another quotation might be.
"""

import uuid
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal

from app.shared.services.rounding import rounded

# As amounts are kept (`numeric(19,4)`).
_SCALE = 4


@dataclass(frozen=True)
class Offer:
    """One quotation: its prices, by the line of the request for quotation."""

    id: uuid.UUID
    currency: str
    delivery_cost: Decimal
    unit_prices: Mapping[uuid.UUID, Decimal]


@dataclass(frozen=True)
class ComparedOffer:
    is_complete: bool
    # In the currency compared in, or None without a rate.
    total: Decimal | None
    amounts: Mapping[uuid.UUID, Decimal | None]
    is_lowest: bool
    lowest_lines: frozenset[uuid.UUID]


def line_amount(quantity: Decimal, unit_price: Decimal) -> Decimal:
    return rounded(quantity * unit_price, _SCALE)


def compare(
    offers: Sequence[Offer],
    quantities: Mapping[uuid.UUID, Decimal],
    rates: Mapping[str, Decimal],
) -> dict[uuid.UUID, ComparedOffer]:
    """`rates` are to the currency compared in, whose own is 1. Offers that are equal are all the
    lowest."""

    def converted(amount: Decimal, currency: str) -> Decimal | None:
        rate = rates.get(currency)
        return None if rate is None else rounded(amount * rate, _SCALE)

    amounts = {
        offer.id: {
            line_id: converted(line_amount(quantities[line_id], price), offer.currency)
            for line_id, price in offer.unit_prices.items()
        }
        for offer in offers
    }
    totals = {
        offer.id: converted(
            sum(
                (line_amount(quantities[each], price) for each, price in offer.unit_prices.items()),
                offer.delivery_cost,
            ),
            offer.currency,
        )
        for offer in offers
    }
    complete = {offer.id for offer in offers if offer.unit_prices.keys() == quantities.keys()}
    lowest = _lowest([totals[each] for each in complete])
    lowest_of_line = {
        line_id: _lowest([each[line_id] for each in amounts.values() if line_id in each])
        for line_id in quantities
    }
    return {
        offer.id: ComparedOffer(
            is_complete=offer.id in complete,
            total=totals[offer.id],
            amounts=amounts[offer.id],
            is_lowest=offer.id in complete and _is(totals[offer.id], lowest),
            lowest_lines=frozenset(
                line_id
                for line_id, amount in amounts[offer.id].items()
                if _is(amount, lowest_of_line[line_id])
            ),
        )
        for offer in offers
    }


def _lowest(amounts: Collection[Decimal | None]) -> Decimal | None:
    known = [amount for amount in amounts if amount is not None]
    return min(known) if known and len(known) == len(amounts) else None


def _is(amount: Decimal | None, lowest: Decimal | None) -> bool:
    return amount is not None and amount == lowest
