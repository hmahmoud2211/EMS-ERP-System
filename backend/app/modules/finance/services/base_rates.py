"""The day's rates to the organization's base currency (ACCOUNTING_RULES §7), for modules that
compare amounts without posting them (D-168)."""

import uuid
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.finance.repositories.entries import PostingReads
from app.modules.organizations.interface import Organization


@dataclass(frozen=True)
class BaseRates:
    base_currency: str
    # What one of each currency is worth in the base currency, whose own is 1.
    rates: Mapping[str, Decimal]


async def rates_to_base(
    session: AsyncSession, organization_id: uuid.UUID, currencies: Collection[str], on: date
) -> BaseRates:
    """A currency without a rate on that day is missing: none is guessed."""
    organization = await session.get_one(Organization, organization_id)
    base = organization.base_currency_code
    foreign = set(currencies) - {base}
    rates = await PostingReads(session, organization_id).rates(foreign, on) if foreign else {}
    return BaseRates(base, rates | {base: Decimal(1)})
