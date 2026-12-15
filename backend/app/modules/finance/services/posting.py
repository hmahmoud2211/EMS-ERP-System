"""Posting an entry: the one way into the ledger (ACCOUNTING_RULES §1, §3; D-095).

Manual entries and other modules' postings both end here. In the caller's transaction, so an entry
and the document it is for are committed together or not at all (I-7):

1. The entry date's period must be open, and stays open until the transaction ends (I-5).
2. The lines are checked (`LineChecks`), and their accounts stay as they are meanwhile.
3. Each line is converted at the rate of the entry date, and the entry must balance (I-1).
4. Its number is taken last, so other entries of the journal wait as briefly as they can (I-10).

The database checks the balance again, and lets nothing change a posted entry (I-4).
"""

import uuid
from collections.abc import Callable, Sequence
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.finance.enums import EntryStatus, PeriodStatus
from app.modules.finance.events import ENTRY_POSTED, EntryPosted
from app.modules.finance.exceptions import FinanceError, finance_error
from app.modules.finance.models import AccountingPeriod, Journal, JournalEntry, JournalLine
from app.modules.finance.numbering import JOURNAL_ENTRY
from app.modules.finance.repositories.entries import PostingReads
from app.modules.finance.repositories.records import RecordRepository
from app.modules.finance.services.common import problem
from app.modules.finance.services.conversion import ZERO, to_base
from app.modules.finance.services.line_checks import LineChecks
from app.modules.organizations.interface import Organization
from app.modules.settings.interface import allocate_number
from app.shared.repositories.reference import get_currency
from app.shared.services.audit.events import record_event
from app.shared.services.outbox import emit
from app.shared.services.records import ReferenceCheck, found

MIN_LINES: Final = 2
BASE_RATE: Final = Decimal(1)


class PostingService:
    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        self.session = session
        self.organization_id = organization_id
        self.reads = PostingReads(session, organization_id)

    async def post(
        self,
        entry: JournalEntry,
        lines: Sequence[JournalLine],
        posted_by: uuid.UUID | None,
        allow: Callable[[Decimal], None] | None = None,
    ) -> JournalEntry:
        """Posts a draft that is already stored with its lines. `allow` may still refuse it, now
        that its total in the base currency is known."""
        period = await self.open_period(entry.entry_date)
        journal = await self._journal(entry.journal_id)
        await LineChecks(self.session, self.organization_id).check(lines, posting=True)
        total = await self._convert(entry.entry_date, lines)
        if allow is not None:
            allow(total)
        return await self.finish(entry, journal, period, total, posted_by)

    async def open_period(self, on: date) -> AccountingPeriod:
        period = await self.reads.period(on)
        if period is None:
            raise finance_error(FinanceError.NO_PERIOD)
        if period.status != PeriodStatus.OPEN:
            raise AppError(ErrorCode.PERIOD_LOCKED)
        return period

    async def finish(
        self,
        entry: JournalEntry,
        journal: Journal,
        period: AccountingPeriod,
        total: Decimal,
        posted_by: uuid.UUID | None,
    ) -> JournalEntry:
        """Numbers the entry and marks it posted. Its lines already have their base amounts."""
        # Before the entry: once it is posted, the database refuses any change of its lines.
        await self.session.flush()
        entry.number = await allocate_number(
            self.session, JOURNAL_ENTRY, self.organization_id, entry.entry_date, journal.code
        )
        entry.accounting_period_id = period.id
        entry.total = total
        entry.posted_by_id = posted_by
        entry.posted_at = datetime.now(UTC)
        entry.status = EntryStatus.POSTED
        await self.session.flush()
        await self._announce(entry)
        return entry

    async def _journal(self, journal_id: uuid.UUID) -> Journal:
        """Its code is the number's series, so it stays as it is until the transaction ends."""
        repository = RecordRepository(self.session, Journal, self.organization_id)
        journal = (await repository.among({journal_id}, share=True)).get(journal_id)
        references = ReferenceCheck()
        references.check("journal_id", journal)
        references.raise_if_any()
        return found(journal)

    async def _convert(self, on: date, lines: Sequence[JournalLine]) -> Decimal:
        """Gives each line its rate and its side in the base currency. Returns the total."""
        organization = await self.session.get_one(Organization, self.organization_id)
        base = found(await get_currency(self.session, organization.base_currency_code))
        foreign = {line.currency_code for line in lines} - {base.code}
        rates = await self.reads.rates(foreign, on) if foreign else {}
        if missing := sorted(foreign - rates.keys()):
            raise _rates_missing(lines, missing, on)
        rates[base.code] = BASE_RATE
        amounts = [(line.amount_currency, line.currency_code) for line in lines]
        converted = to_base(amounts, rates, base.minor_units)
        for line, amount in zip(lines, converted, strict=True):
            line.exchange_rate = rates[line.currency_code]
            line.debit, line.credit = max(amount, ZERO), max(-amount, ZERO)
        debits = sum((max(amount, ZERO) for amount in converted), ZERO)
        credits_ = sum((max(-amount, ZERO) for amount in converted), ZERO)
        if len(lines) < MIN_LINES or debits != credits_:
            totals = {"debit": str(debits), "credit": str(credits_), "currency": base.code}
            detail = problem("lines", FieldErrorCode.OUT_OF_RANGE, "totals_differ", totals)
            raise finance_error(FinanceError.UNBALANCED_ENTRY, [detail])
        return debits

    async def _announce(self, entry: JournalEntry) -> None:
        record_event(
            self.session,
            "finance.journal_entry.posted",
            organization_id=self.organization_id,
            entity_type="finance.journal_entry",
            entity_id=entry.id,
            details={"number": entry.number, "total": entry.total},
        )
        payload = EntryPosted(
            entry_id=entry.id,
            posting_kind=entry.posting_kind,
            source_type=entry.source_type,
            source_id=entry.source_id,
        )
        await emit(
            self.session,
            ENTRY_POSTED,
            payload,
            aggregate_id=entry.id,
            organization_id=self.organization_id,
        )


def _rates_missing(lines: Sequence[JournalLine], missing: Sequence[str], on: date) -> AppError:
    """Names every line whose currency has no rate that day: none is guessed (§7)."""
    details = [
        field_detail(
            f"lines.{index}.currency_code",
            FieldErrorCode.INVALID_REFERENCE,
            {"currency": line.currency_code, "date": on.isoformat()},
            message_key="errors.finance.no_rate",
        )
        for index, line in enumerate(lines)
        if line.currency_code in missing
    ]
    return finance_error(FinanceError.EXCHANGE_RATE_MISSING, details)
