"""Queries for journal entries: their lines, what links to them, and what posting one reads."""

import uuid
from collections.abc import Collection
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.finance.enums import EntryStatus
from app.modules.finance.models import (
    AccountingPeriod,
    AccountRoleMapping,
    ExchangeRate,
    FinanceSettings,
    Journal,
    JournalEntry,
    JournalLine,
)
from app.modules.finance.repositories.records import RecordRepository
from app.shared.models.reference import Currency
from app.shared.services.postings import JournalType


class EntryRepository(RecordRepository[JournalEntry]):
    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        super().__init__(session, JournalEntry, organization_id)

    async def lines(self, entry_id: uuid.UUID) -> list[JournalLine]:
        statement = (
            select(JournalLine)
            .where(
                JournalLine.organization_id == self.organization_id,
                JournalLine.journal_entry_id == entry_id,
            )
            .order_by(JournalLine.line_no)
        )
        return list((await self.session.execute(statement)).scalars())

    async def posted_for(
        self, source_type: str, source_id: uuid.UUID, posting_kind: str
    ) -> JournalEntry | None:
        """The one entry that stands for the source (I-6)."""
        return await self.one(
            JournalEntry.source_type == source_type,
            JournalEntry.source_id == source_id,
            JournalEntry.posting_kind == posting_kind,
            JournalEntry.status == EntryStatus.POSTED,
        )

    async def reversal_of(self, entry_id: uuid.UUID) -> JournalEntry | None:
        return await self.one(JournalEntry.reversal_of_id == entry_id)


class PostingReads:
    """What posting needs to know, each read once."""

    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        self.session = session
        self.organization_id = organization_id

    async def period(self, on: date) -> AccountingPeriod | None:
        """The period holding the date. Nobody can lock it until the transaction ends (I-5)."""
        statement = (
            select(AccountingPeriod)
            .where(
                AccountingPeriod.organization_id == self.organization_id,
                AccountingPeriod.start_date <= on,
                AccountingPeriod.end_date >= on,
            )
            .with_for_update(read=True)
            .execution_options(populate_existing=True)
        )
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def rates(self, currencies: Collection[str], on: date) -> dict[str, Decimal]:
        """That day's rates. A currency without one is missing: no other day's stands in."""
        statement = select(ExchangeRate.currency_code, ExchangeRate.rate).where(
            ExchangeRate.organization_id == self.organization_id,
            ExchangeRate.currency_code.in_(currencies),
            ExchangeRate.rate_date == on,
        )
        return {row.currency_code: row.rate for row in await self.session.execute(statement)}

    async def currencies(self, codes: Collection[str]) -> dict[str, Currency]:
        statement = select(Currency).where(Currency.code.in_(codes))
        return {each.code: each for each in (await self.session.execute(statement)).scalars()}

    async def accounts_of(self, roles: Collection[str]) -> dict[str, uuid.UUID]:
        statement = select(AccountRoleMapping.role, AccountRoleMapping.account_id).where(
            AccountRoleMapping.organization_id == self.organization_id,
            AccountRoleMapping.role.in_(roles),
        )
        return {row.role: row.account_id for row in await self.session.execute(statement)}

    async def default_journal(self, journal_type: JournalType) -> Journal | None:
        statement = select(Journal).where(
            Journal.organization_id == self.organization_id,
            Journal.journal_type == journal_type,
            Journal.is_default,
        )
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def settings(self) -> FinanceSettings | None:
        statement = select(FinanceSettings).where(
            FinanceSettings.organization_id == self.organization_id
        )
        return (await self.session.execute(statement)).scalar_one_or_none()
