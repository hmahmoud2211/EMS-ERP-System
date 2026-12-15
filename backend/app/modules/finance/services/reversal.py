"""Reversing an entry (ACCOUNTING_RULES §4, D-095): the only correction there is.

The reversal has the original's lines with their sides swapped, at the rates they were posted at,
so the two add up to nothing whatever the rates are now. It is posted even where an account, a
currency, or the journal was switched off since: a mistake must stay correctable.
"""

import uuid
from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.finance.enums import EntryStatus, PeriodStatus
from app.modules.finance.events import ENTRY_REVERSED, EntryReversed
from app.modules.finance.exceptions import FinanceError, finance_error
from app.modules.finance.models import AccountingPeriod, Journal, JournalEntry, JournalLine
from app.modules.finance.postings import REVERSAL
from app.modules.finance.repositories.entries import EntryRepository, PostingReads
from app.modules.finance.repositories.records import RecordRepository
from app.modules.finance.services.common import invalid
from app.modules.finance.services.posting import PostingService
from app.modules.organizations.interface import Organization
from app.shared.services.audit.events import record_event
from app.shared.services.outbox import emit
from app.shared.services.records import found


class ReversalService:
    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        self.session = session
        self.organization_id = organization_id
        self.entries = EntryRepository(session, organization_id)
        self.posting = PostingService(session, organization_id)

    async def reverse(
        self,
        original: JournalEntry,
        reason: str,
        on: date | None,
        reversed_by: uuid.UUID | None,
    ) -> JournalEntry:
        """The entry that undoes `original`, which the caller has locked. Asking again gives the
        same one. Without `on`, it has the original's date while that period is open, and today's
        otherwise."""
        if original.status == EntryStatus.REVERSED:
            return found(await self.entries.reversal_of(original.id))
        if original.status != EntryStatus.POSTED:
            raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
        if original.reversal_of_id is not None:
            raise finance_error(FinanceError.IS_A_REVERSAL)
        if on is not None and on < original.entry_date:
            bounds = {"ge": original.entry_date.isoformat()}
            invalid(field_detail("reversal_date", FieldErrorCode.OUT_OF_RANGE, bounds))
        period, entry_date = await self._when(original, on)
        reversal = await self._draft(original, reason, entry_date, reversed_by)
        original.status = EntryStatus.REVERSED
        journals = RecordRepository(self.session, Journal, self.organization_id)
        journal = (await journals.among({original.journal_id}, share=True))[original.journal_id]
        total = found(original.total)
        await self.posting.finish(reversal, journal, period, total, reversed_by)
        await self._announce(original, reversal)
        return reversal

    async def _when(self, original: JournalEntry, on: date | None) -> tuple[AccountingPeriod, date]:
        if on is None:
            reads = PostingReads(self.session, self.organization_id)
            period = await reads.period(original.entry_date)
            if period is not None and period.status == PeriodStatus.OPEN:
                return period, original.entry_date
            organization = await self.session.get_one(Organization, self.organization_id)
            on = datetime.now(UTC).astimezone(ZoneInfo(organization.timezone)).date()
            on = max(on, original.entry_date)
        return await self.posting.open_period(on), on

    async def _draft(
        self, original: JournalEntry, reason: str, entry_date: date, prepared_by: uuid.UUID | None
    ) -> JournalEntry:
        reversal = JournalEntry(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            journal_id=original.journal_id,
            entry_date=entry_date,
            description=reason,
            posting_kind=REVERSAL.code,
            reversal_of_id=original.id,
            prepared_by_id=prepared_by,
            status=EntryStatus.DRAFT,
        )
        self.session.add(reversal)
        await self.session.flush()  # Before its lines, which refer to it.
        for line in await self.entries.lines(original.id):
            self.session.add(_swapped(line, reversal.id))
        return reversal

    async def _announce(self, original: JournalEntry, reversal: JournalEntry) -> None:
        record_event(
            self.session,
            "finance.journal_entry.reversed",
            organization_id=self.organization_id,
            entity_type="finance.journal_entry",
            entity_id=original.id,
            details={"number": original.number, "reversed_by": reversal.number},
        )
        payload = EntryReversed(
            entry_id=original.id,
            reversal_id=reversal.id,
            source_type=original.source_type,
            source_id=original.source_id,
        )
        await emit(
            self.session,
            ENTRY_REVERSED,
            payload,
            aggregate_id=original.id,
            organization_id=self.organization_id,
        )


def _swapped(line: JournalLine, entry_id: uuid.UUID) -> JournalLine:
    return JournalLine(
        organization_id=line.organization_id,
        journal_entry_id=entry_id,
        line_no=line.line_no,
        account_id=line.account_id,
        currency_code=line.currency_code,
        amount_currency=-line.amount_currency,
        exchange_rate=line.exchange_rate,
        debit=line.credit,
        credit=line.debit,
        cost_center_id=line.cost_center_id,
        analytic_account_id=line.analytic_account_id,
        finance_partner_id=line.finance_partner_id,
        description=line.description,
    )
