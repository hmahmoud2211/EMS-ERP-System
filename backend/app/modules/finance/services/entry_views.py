"""Builds the read models of entries, with a fixed number of queries per page (D-095)."""

import uuid
from collections import defaultdict
from collections.abc import Collection, Sequence
from decimal import Decimal

from app.modules.finance.enums import EntryStatus
from app.modules.finance.models import (
    Account,
    AnalyticAccount,
    FinancePartner,
    Journal,
    JournalEntry,
    JournalLine,
)
from app.modules.finance.repositories.entries import EntryRepository
from app.modules.finance.repositories.records import RecordRepository
from app.modules.finance.schemas.accounts import AccountSummary
from app.modules.finance.schemas.entries import (
    AnalyticAccountSummary,
    CurrencyTotal,
    FinancePartnerSummary,
    JournalEntryListItem,
    JournalEntryRead,
    JournalEntrySummary,
    JournalLineRead,
)
from app.modules.finance.schemas.journals import JournalSummary
from app.modules.finance.services.common import FinanceService
from app.modules.finance.services.conversion import ZERO
from app.modules.finance.services.line_checks import line_ids
from app.modules.organizations.interface import (
    CostCenter,
    CostCenterSummary,
    Organization,
    find_all,
)
from app.modules.users.interface import user_summaries


class EntryViews(FinanceService):
    async def list_items(self, entries: Collection[JournalEntry]) -> list[JournalEntryListItem]:
        journals = RecordRepository(self.session, Journal, self.organization_id)
        by_id = await journals.among({each.journal_id for each in entries})
        prepared_by = {each.prepared_by_id for each in entries if each.prepared_by_id}
        people = await user_summaries(self.session, prepared_by)
        organization = await self.session.get_one(Organization, self.organization_id)
        return [
            JournalEntryListItem(
                id=entry.id,
                number=entry.number,
                journal=JournalSummary.model_validate(by_id[entry.journal_id]),
                entry_date=entry.entry_date,
                description=entry.description,
                status=EntryStatus(entry.status),
                posting_kind=entry.posting_kind,
                total=entry.total,
                base_currency_code=organization.base_currency_code,
                prepared_by=people.get(entry.prepared_by_id) if entry.prepared_by_id else None,
                version=entry.version,
                created_at=entry.created_at,
                updated_at=entry.updated_at,
            )
            for entry in entries
        ]

    async def read(self, entry: JournalEntry) -> JournalEntryRead:
        [item] = await self.list_items([entry])
        entries = EntryRepository(self.session, self.organization_id)
        lines = await entries.lines(entry.id)
        reversal_of = await entries.get(entry.reversal_of_id) if entry.reversal_of_id else None
        reversed_by = await entries.reversal_of(entry.id)
        posted_by = {entry.posted_by_id} if entry.posted_by_id else set()
        posters = await user_summaries(self.session, posted_by)
        is_draft = entry.status == EntryStatus.DRAFT
        return JournalEntryRead(
            **item.model_dump(),
            lines=await self._lines(lines),
            totals=_totals(lines),
            source_type=entry.source_type,
            source_id=entry.source_id,
            posted_by=posters.get(entry.posted_by_id) if entry.posted_by_id else None,
            posted_at=entry.posted_at,
            reversal_of=_summary(reversal_of),
            reversed_by=_summary(reversed_by),
            can_update=is_draft and entry.prepared_by_id == self.user_id,
        )

    async def _lines(self, lines: Sequence[JournalLine]) -> list[JournalLineRead]:
        accounts = await self._among(Account, {line.account_id for line in lines})
        analytic = await self._among(AnalyticAccount, line_ids(lines, "analytic_account_id"))
        partners = await self._among(FinancePartner, line_ids(lines, "finance_partner_id"))
        of_lines = line_ids(lines, "cost_center_id")
        cost_centers = await find_all(self.session, self.organization_id, CostCenter, of_lines)
        return [
            JournalLineRead(
                line_no=line.line_no,
                account=AccountSummary.model_validate(accounts[line.account_id]),
                debit=line.amount_currency if line.amount_currency > 0 else None,
                credit=-line.amount_currency if line.amount_currency < 0 else None,
                currency_code=line.currency_code,
                exchange_rate=line.exchange_rate,
                base_debit=line.debit,
                base_credit=line.credit,
                cost_center=CostCenterSummary.model_validate(cost_centers[line.cost_center_id])
                if line.cost_center_id
                else None,
                analytic_account=AnalyticAccountSummary.model_validate(
                    analytic[line.analytic_account_id]
                )
                if line.analytic_account_id
                else None,
                finance_partner=FinancePartnerSummary.model_validate(
                    partners[line.finance_partner_id]
                )
                if line.finance_partner_id
                else None,
                description=line.description,
            )
            for line in lines
        ]

    async def _among[ModelT](
        self, model: type[ModelT], ids: Collection[uuid.UUID]
    ) -> dict[uuid.UUID, ModelT]:
        return await RecordRepository(self.session, model, self.organization_id).among(ids)


def _totals(lines: Sequence[JournalLine]) -> list[CurrencyTotal]:
    """What the app shows under a draft: the lines' sums, each currency on its own."""
    sides: dict[str, list[Decimal]] = defaultdict(lambda: [ZERO, ZERO])
    for line in lines:
        sides[line.currency_code][line.amount_currency < 0] += abs(line.amount_currency)
    return [
        CurrencyTotal(currency_code=code, debit=debit, credit=credit)
        for code, (debit, credit) in sides.items()
    ]


def _summary(entry: JournalEntry | None) -> JournalEntrySummary | None:
    return JournalEntrySummary.model_validate(entry) if entry else None
