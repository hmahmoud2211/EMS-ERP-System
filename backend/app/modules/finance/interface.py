"""Public interface of `finance`, the only part other modules may import (ARCHITECTURE §6.2).

- `post`: posts a document's entry, in the document's own transaction (ACCOUNTING_RULES §3). Its
  module declares the kind of posting on `registry.postings` (`app.shared.services.postings`).
- `reverse`: undoes it, for a document that is cancelled or corrected (§4).
- `debit` and `credit`: the lines. `AccountRole` names an account by what it is for, never by code.
- `keep_analytic_account` and `keep_partner`: what a module's project or customer is to the ledger.
  Call them when it is created and whenever its name or status changes; lines name the ids.
- `analytic_costs`: what the ledger has posted as costs of an analytic account (D-137).
- `rates_to_base`: a day's exchange rates, for comparing amounts without posting them.
"""

import uuid
from collections.abc import Sequence
from datetime import date
from decimal import Decimal
from typing import TypedDict, Unpack

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.finance.enums import AccountRole, PartnerKind
from app.modules.finance.repositories.costs import analytic_costs
from app.modules.finance.services import dimensions
from app.modules.finance.services.base_rates import BaseRates, rates_to_base
from app.modules.finance.services.source_postings import (
    EntryRef,
    Posting,
    PostingLine,
    SourcePostings,
    SourceRef,
    entry_ref,
)
from app.shared.services.postings import PostingKind

__all__ = [
    "AccountRole",
    "BaseRates",
    "EntryRef",
    "PartnerKind",
    "PostingLine",
    "SourceRef",
    "analytic_costs",
    "credit",
    "debit",
    "keep_analytic_account",
    "keep_partner",
    "post",
    "rates_to_base",
    "reverse",
]


class LineDetails(TypedDict, total=False):
    """What a line is counted by, and a text of its own."""

    cost_center_id: uuid.UUID | None
    analytic_account_id: uuid.UUID | None
    finance_partner_id: uuid.UUID | None
    description: str | None


def debit(
    account: AccountRole | uuid.UUID, amount: Decimal, currency: str, **details: Unpack[LineDetails]
) -> PostingLine:
    """`amount` is above zero, and rounded to the currency's minor units."""
    return _line(account, amount, 1, currency, details)


def credit(
    account: AccountRole | uuid.UUID, amount: Decimal, currency: str, **details: Unpack[LineDetails]
) -> PostingLine:
    """`amount` is above zero, and rounded to the currency's minor units."""
    return _line(account, amount, -1, currency, details)


def _line(
    account: AccountRole | uuid.UUID,
    amount: Decimal,
    sign: int,
    currency: str,
    details: LineDetails,
) -> PostingLine:
    if amount <= 0:
        msg = "A line's amount is above zero: its side says which way it goes"
        raise ValueError(msg)
    return PostingLine(account, amount * sign, currency, **details)


async def post(
    session: AsyncSession,
    organization_id: uuid.UUID,
    source: SourceRef,
    kind: PostingKind,
    *,
    entry_date: date,
    lines: Sequence[PostingLine],
    description: str,
    prepared_by: uuid.UUID | None,
) -> EntryRef:
    """The document's one entry of this kind, posted now or before (I-6). It doesn't commit.

    Raises `period_locked`, `finance.no_period`, `finance.journal_missing`,
    `finance.account_role_unmapped`, `finance.exchange_rate_missing`, `finance.unbalanced_entry`,
    `finance.dimension_missing`, or `validation_error` for a line that can't be what it says.
    """
    postings = SourcePostings(session, organization_id)
    posting = Posting(entry_date, lines, description, prepared_by)
    return entry_ref(await postings.post(source, kind, posting))


async def reverse(
    session: AsyncSession,
    organization_id: uuid.UUID,
    source: SourceRef,
    kind: PostingKind,
    *,
    reason: str,
    reversed_by: uuid.UUID | None,
    on: date | None = None,
) -> EntryRef | None:
    """Reverses the document's entry of this kind. It may then be posted anew, corrected. None
    when nothing of it is posted. `on` is as for a reversal by hand: the entry's own date while
    its period is open, and today's otherwise. It doesn't commit."""
    postings = SourcePostings(session, organization_id)
    entry = await postings.reverse(source, kind, reason, on, reversed_by)
    return None if entry is None else entry_ref(entry)


async def keep_analytic_account(
    session: AsyncSession,
    organization_id: uuid.UUID,
    source: SourceRef,
    *,
    code: str,
    name_en: str | None,
    name_ar: str | None,
    is_active: bool = True,
) -> uuid.UUID:
    """The id of the source's analytic account, created or brought up to date."""
    values = {"code": code, "name_en": name_en, "name_ar": name_ar, "status": is_active}
    return await dimensions.keep_analytic_account(session, organization_id, source, values)


async def keep_partner(
    session: AsyncSession,
    organization_id: uuid.UUID,
    kind: PartnerKind,
    source: SourceRef,
    *,
    name_en: str | None,
    name_ar: str | None,
    is_active: bool = True,
) -> uuid.UUID:
    """The id of the source's partner of this kind, created or brought up to date."""
    values = {"name_en": name_en, "name_ar": name_ar, "status": is_active}
    return await dimensions.keep_partner(session, organization_id, kind, source, values)
