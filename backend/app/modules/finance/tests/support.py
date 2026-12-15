"""Test support for finance: one organization's books, made directly (D-095).

Records are as the services would leave them, so a test of one endpoint doesn't depend on others.
The organization keeps its books in EGP, and its fiscal year starts in January. Every account, name,
rate, and amount is synthetic.
"""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal
from itertools import pairwise
from typing import Any, Final

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.finance.enums import AccountType, EntryStatus, PartnerKind, PeriodStatus
from app.modules.finance.interface import keep_analytic_account, keep_partner
from app.modules.finance.models import (
    Account,
    AccountingPeriod,
    AccountRoleMapping,
    ExchangeRate,
    FinanceSettings,
    FiscalYear,
    Journal,
    JournalEntry,
    JournalLine,
)
from app.modules.finance.services.fiscal_years import month_starts
from app.modules.finance.services.posting import PostingService
from app.modules.finance.services.source_postings import SourceRef
from app.modules.organizations.tests.factories import OrgRecords, StructureFactories
from app.shared.registries import ModuleRegistry
from app.shared.services.configuration import FeatureFlagDefinition
from app.shared.services.postings import JournalType
from app.shared.services.tree import path_under
from tests.support.access import Caller, GrantTable, ensure_test_user

MODULES: Final = ("users", "organizations", "settings", "finance")
API: Final = "/api/v1"
ACCOUNTS: Final = f"{API}/accounts"
ROLES: Final = f"{API}/account-roles"
JOURNALS: Final = f"{API}/journals"
YEARS: Final = f"{API}/fiscal-years"
PERIODS: Final = f"{API}/accounting-periods"
RATES: Final = f"{API}/exchange-rates"
ENTRIES: Final = f"{API}/journal-entries"
SETTINGS: Final = f"{API}/finance-settings"

YEAR: Final = 2027
DAY: Final = date(YEAR, 3, 10)
SUBTYPES: Final = {
    AccountType.ASSET: "bank",
    AccountType.LIABILITY: "payable",
    AccountType.EQUITY: "capital",
    AccountType.INCOME: "revenue",
    AccountType.EXPENSE: "operating_expense",
}


def switched_on(registry: ModuleRegistry) -> None:
    """The module's flag starts off until Phase 2 passes its gate."""
    flag = FeatureFlagDefinition("module.finance", default=True)
    registry.feature_flags[flag.key] = flag


@dataclass(frozen=True)
class Line:
    """A debit, or with a negative amount a credit."""

    account_id: uuid.UUID
    amount: str
    currency: str = "EGP"
    details: dict[str, Any] = field(default_factory=dict)

    def written(self) -> dict[str, Any]:
        """As a request sends it."""
        side = "credit" if self.amount.startswith("-") else "debit"
        details = {name: str(value) for name, value in self.details.items()}
        return {
            "account_id": str(self.account_id),
            side: self.amount.removeprefix("-"),
            "currency_code": self.currency,
            **details,
        }


@dataclass
class Books:
    session: AsyncSession
    records: OrgRecords
    grants: GrantTable
    factories: StructureFactories
    _sequence: int = field(default=0)

    @property
    def organization_id(self) -> uuid.UUID:
        return self.records.organization_id

    def caller(self, *permissions: str, user_id: uuid.UUID | None = None, **options: Any) -> Caller:
        caller = Caller(user_id or uuid.uuid7(), self.organization_id)
        self.grants.grant(caller.user_id, self.organization_id, *permissions, **options)
        return caller

    async def user(self) -> uuid.UUID:
        user_id = uuid.uuid7()
        await ensure_test_user(self.session, user_id)
        return user_id

    async def account(
        self,
        account_type: AccountType = AccountType.ASSET,
        *,
        parent: uuid.UUID | None = None,
        is_postable: bool = True,
        **values: Any,
    ) -> uuid.UUID:
        above = await self.session.get_one(Account, parent) if parent else None
        account_id = uuid.uuid7()
        account = Account(
            id=account_id,
            path=path_under(above, account_id),
            parent_id=parent,
            account_type=account_type,
            is_postable=is_postable,
            **{"subtype": SUBTYPES[account_type] if is_postable else None} | values,
        )
        return await self._added(account, name="account")

    async def role(self, role: str, account_id: uuid.UUID) -> None:
        mapping = AccountRoleMapping(
            organization_id=self.organization_id, role=role, account_id=account_id
        )
        self.session.add(mapping)
        await self.session.commit()

    async def journal(
        self, journal_type: JournalType = JournalType.GENERAL, **values: Any
    ) -> uuid.UUID:
        """Its type's default, unless told otherwise."""
        journal = Journal(
            id=uuid.uuid7(), journal_type=journal_type, **{"is_default": True} | values
        )
        return await self._added(journal, name="journal")

    async def year(self, start_year: int = YEAR, start_month: int = 1) -> uuid.UUID:
        starts = month_starts(start_year, start_month)
        year = FiscalYear(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            name=f"FY{start_year}",
            start_date=starts[0],
            end_date=starts[-1] - timedelta(days=1),
        )
        self.session.add(year)
        await self.session.flush()
        self.session.add_all(
            AccountingPeriod(
                organization_id=self.organization_id,
                fiscal_year_id=year.id,
                period_no=number,
                start_date=first,
                end_date=following - timedelta(days=1),
            )
            for number, (first, following) in enumerate(pairwise(starts), start=1)
        )
        await self.session.commit()
        return year.id

    async def period_id(self, on: date = DAY) -> uuid.UUID:
        statement = select(AccountingPeriod.id).where(
            AccountingPeriod.organization_id == self.organization_id,
            AccountingPeriod.start_date <= on,
            AccountingPeriod.end_date >= on,
        )
        return (await self.session.execute(statement)).scalar_one()

    async def lock(self, on: date = DAY, status: PeriodStatus = PeriodStatus.LOCKED) -> None:
        period = await self.session.get_one(AccountingPeriod, await self.period_id(on))
        period.status, period.locked_at = status, period.created_at
        await self.session.commit()

    async def rate(self, currency: str, rate: str, on: date = DAY) -> uuid.UUID:
        record = ExchangeRate(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            currency_code=currency,
            rate_date=on,
            rate=Decimal(rate),
        )
        self.session.add(record)
        await self.session.commit()
        return record.id

    async def threshold(self, amount: str | None) -> None:
        settings = FinanceSettings(
            organization_id=self.organization_id,
            dual_control_threshold=Decimal(amount) if amount else None,
        )
        self.session.add(settings)
        await self.session.commit()

    async def analytic_account(self, **values: Any) -> uuid.UUID:
        self._sequence += 1
        details = {"code": f"PRJ-{self._sequence}", "name_en": "Synthetic project", "name_ar": None}
        source = SourceRef("projects.project", uuid.uuid7())
        account_id = await keep_analytic_account(
            self.session, self.organization_id, source, **details | values
        )
        await self.session.commit()
        return account_id

    async def partner(self, kind: PartnerKind = PartnerKind.CUSTOMER, **values: Any) -> uuid.UUID:
        details = {"name_en": "Synthetic customer", "name_ar": None}
        source = SourceRef("crm.customer", uuid.uuid7())
        partner_id = await keep_partner(
            self.session, self.organization_id, kind, source, **details | values
        )
        await self.session.commit()
        return partner_id

    async def draft(
        self,
        journal_id: uuid.UUID,
        lines: Sequence[Line],
        *,
        prepared_by: uuid.UUID | None = None,
        **values: Any,
    ) -> uuid.UUID:
        prepared_by = prepared_by or uuid.uuid7()
        await ensure_test_user(self.session, prepared_by)
        entry = JournalEntry(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            journal_id=journal_id,
            prepared_by_id=prepared_by,
            **{
                "entry_date": DAY,
                "description": "Synthetic entry",
                "posting_kind": "manual",
                "status": EntryStatus.DRAFT,
            }
            | values,
        )
        self.session.add(entry)
        await self.session.flush()
        self.session.add_all(
            JournalLine(
                organization_id=self.organization_id,
                journal_entry_id=entry.id,
                line_no=number,
                account_id=line.account_id,
                amount_currency=Decimal(line.amount),
                currency_code=line.currency,
                **line.details,
            )
            for number, line in enumerate(lines, start=1)
        )
        await self.session.commit()
        return entry.id

    async def posted(
        self, journal_id: uuid.UUID, lines: Sequence[Line], **values: Any
    ) -> uuid.UUID:
        """Posted as the services post it, with its number and its event."""
        entry_id = await self.draft(journal_id, lines, **values)
        entry = await self.session.get_one(JournalEntry, entry_id)
        service = PostingService(self.session, self.organization_id)
        await service.post(entry, await self.lines(entry_id), await self.user())
        await self.session.commit()
        return entry_id

    async def lines(self, entry_id: uuid.UUID) -> list[JournalLine]:
        statement = (
            select(JournalLine)
            .where(JournalLine.journal_entry_id == entry_id)
            .order_by(JournalLine.line_no)
            .execution_options(populate_existing=True)
        )
        return list((await self.session.execute(statement)).scalars())

    async def entry(self, entry_id: uuid.UUID) -> JournalEntry:
        return await self.session.get_one(JournalEntry, entry_id, populate_existing=True)

    async def change(self, model: type[Any], record_id: uuid.UUID, **values: Any) -> None:
        await self.session.execute(update(model).where(model.id == record_id).values(**values))
        await self.session.commit()

    async def _added(self, record: Any, *, name: str) -> uuid.UUID:
        """Committed, as a request that fails rolls back what was only flushed."""
        self._sequence += 1
        record.organization_id = self.organization_id
        record.code = record.code or f"{name[0].upper()}{self._sequence:03d}"
        if record.name_en is None and record.name_ar is None:
            record.name_en = f"Synthetic {name} {self._sequence}"
        self.session.add(record)
        await self.session.commit()
        record_id: uuid.UUID = record.id
        return record_id


@dataclass(frozen=True)
class Ledger:
    """Books that are ready to post to: a general journal, the year 2027, and a few accounts."""

    books: Books
    journal_id: uuid.UUID
    bank_id: uuid.UUID
    capital_id: uuid.UUID
    expense_id: uuid.UUID

    def sale(self, amount: str = "100.00", currency: str = "EGP") -> list[Line]:
        """Two lines that balance."""
        return [
            Line(self.bank_id, amount, currency),
            Line(self.capital_id, f"-{amount}", currency),
        ]


async def open_ledger(books: Books) -> Ledger:
    await books.year()
    return Ledger(
        books,
        await books.journal(code="GEN"),
        await books.account(AccountType.ASSET),
        await books.account(AccountType.EQUITY),
        await books.account(AccountType.EXPENSE),
    )
