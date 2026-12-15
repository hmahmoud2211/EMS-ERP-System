"""Races, with real commits on separate connections (D-095).

These tests commit for real, so they delete what they create. Nobody can delete a posted entry:
only the owner of the tables, after switching the ledger's triggers off. The audit trail stays.
"""

import asyncio
import uuid
from collections.abc import AsyncIterator, Callable, Coroutine
from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Final

import pytest
from sqlalchemy import create_engine, delete, func, pool, select, text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.core.exceptions import AppError
from app.core.permissions import AccessContext, Grant
from app.core.security import Principal
from app.modules.finance import interface
from app.modules.finance.enums import EntryStatus
from app.modules.finance.interface import EntryRef, SourceRef, credit, debit
from app.modules.finance.models import Account, AccountingPeriod, Journal, JournalEntry, JournalLine
from app.modules.finance.schemas.entries import JournalEntryReverse
from app.modules.finance.schemas.journals import JournalCreate
from app.modules.finance.services.accounts import AccountService
from app.modules.finance.services.fiscal_years import FiscalYearService
from app.modules.finance.services.journals import JournalService
from app.modules.finance.services.ledger import LedgerService
from app.modules.finance.services.posting import PostingService
from app.modules.finance.tests.support import DAY, Books, Ledger, open_ledger
from app.modules.organizations.tests.factories import StructureFactories
from app.shared.services.postings import JournalType, PostingKind
from app.shared.services.scope import DataScope
from tests.support.access import GrantTable, ensure_test_user
from tests.support.database import DatabaseUrls
from tests.support.locks import until_someone_waits
from tests.support.purge import purge

SALE: Final = PostingKind("test_sale", "crm", JournalType.GENERAL)


def _empty_ledger(database: DatabaseUrls, organization_id: uuid.UUID) -> None:
    """Deletes one organization's entries, as the owner of the tables, in one transaction."""
    engine = create_engine(database.owner_url, poolclass=pool.NullPool)
    models = (JournalLine, JournalEntry)
    with engine.begin() as connection:
        for model in models:
            connection.execute(text(f"ALTER TABLE {model.__tablename__} DISABLE TRIGGER USER"))
            connection.execute(delete(model).where(model.organization_id == organization_id))
        for model in models:
            connection.execute(text(f"ALTER TABLE {model.__tablename__} ENABLE TRIGGER USER"))
    engine.dispose()


@dataclass(frozen=True)
class Race:
    sessions: async_sessionmaker[AsyncSession]
    ledger: Ledger
    user_id: uuid.UUID

    @property
    def organization_id(self) -> uuid.UUID:
        return self.ledger.books.organization_id

    def access(self) -> AccessContext:
        async def everything(permission: str) -> Grant:
            return Grant(permission, DataScope.ORGANIZATION)

        grant = Grant("finance.view", DataScope.ORGANIZATION)
        return AccessContext(Principal(self.user_id), self.organization_id, grant, everything)

    async def post_in(self, session: AsyncSession, source: SourceRef) -> EntryRef:
        """Not committed yet."""
        lines = [
            debit(self.ledger.bank_id, Decimal(5), "EGP"),
            credit(self.ledger.capital_id, Decimal(5), "EGP"),
        ]
        return await interface.post(
            session,
            self.organization_id,
            source,
            SALE,
            entry_date=DAY,
            lines=lines,
            description="Synthetic",
            prepared_by=None,
        )

    async def post_source(self, source: SourceRef) -> EntryRef:
        async with self.sessions() as session:
            posted = await self.post_in(session, source)
            await session.commit()
            return posted

    async def deactivate(self, account_id: uuid.UUID) -> None:
        async with self.sessions() as session:
            await AccountService(session, self.access()).deactivate(account_id, 1)

    async def post_draft(self, entry_id: uuid.UUID) -> None:
        async with self.sessions() as session:
            await LedgerService(session, self.access()).post(entry_id, 1)

    async def reverse(self, entry_id: uuid.UUID) -> None:
        async with self.sessions() as session:
            payload = JournalEntryReverse(version=2, reason="Synthetic")
            await LedgerService(session, self.access()).reverse(entry_id, payload)

    async def create_journal(self, code: str) -> None:
        async with self.sessions() as session:
            payload = JournalCreate(code=code, name_en="Synthetic", journal_type=JournalType.SALES)
            await JournalService(session, self.access()).create(payload)

    async def switch_period(self, period_id: uuid.UUID, version: int, *, lock: bool) -> None:
        async with self.sessions() as session:
            service = FiscalYearService(session, self.access())
            await (service.lock if lock else service.unlock)(period_id, version)

    async def values(self, *columns: Any, where: Any) -> list[Any]:
        async with self.sessions() as session:
            return [tuple(row) for row in await session.execute(select(*columns).where(where))]


@pytest.fixture
async def race(db_engine: AsyncEngine, test_database: DatabaseUrls) -> AsyncIterator[Race]:
    sessions = async_sessionmaker(db_engine, expire_on_commit=False, autoflush=False)
    factories, user_id = StructureFactories(), uuid.uuid7()
    async with sessions() as setup:
        records = await factories.organization_with_structure(setup)
        await ensure_test_user(setup, user_id)
        ledger = await open_ledger(Books(setup, records, GrantTable(), factories))
        try:
            yield Race(sessions, ledger, user_id)
        finally:
            statement = select(JournalEntry.prepared_by_id, JournalEntry.posted_by_id)
            mine = JournalEntry.organization_id == records.organization_id
            people = {each for row in await setup.execute(statement.where(mine)) for each in row}
            await setup.rollback()
    _empty_ledger(test_database, records.organization_id)
    await purge(sessions, records.organization_id, {user_id, *people} - {None})


async def outcomes(*attempts: Coroutine[Any, Any, Any]) -> list[str]:
    """Each attempt's error code, or `done`, sorted."""
    results = await asyncio.gather(*attempts, return_exceptions=True)
    unexpected = [
        r for r in results if isinstance(r, BaseException) and not isinstance(r, AppError)
    ]
    assert not unexpected, unexpected
    return sorted(str(r.code) if isinstance(r, AppError) else "done" for r in results)


async def test_a_document_posted_twice_at_once_has_one_entry(race: Race) -> None:
    """I-6: the second waits for the first, and gets the same entry."""
    source = SourceRef("crm.deal", uuid.uuid7())
    posted = await asyncio.gather(*(race.post_source(source) for _ in range(4)))
    assert {each.number for each in posted} == {"GEN-2027-00001"}
    assert len({each.id for each in posted}) == 1
    mine = JournalEntry.organization_id == race.organization_id
    assert await race.values(func.count(), where=mine) == [(1,)]


async def test_entries_posted_at_once_are_numbered_without_a_gap(race: Race) -> None:
    """I-10."""
    sources = [SourceRef("crm.deal", uuid.uuid7()) for _ in range(5)]
    posted = await asyncio.gather(*(race.post_source(source) for source in sources))
    assert sorted(each.number for each in posted) == [f"GEN-2027-0000{n}" for n in range(1, 6)]


@pytest.mark.parametrize("verb", ["post", "reverse"])
async def test_an_entry_is_posted_and_reversed_once(race: Race, verb: str) -> None:
    books, journal_id = race.ledger.books, race.ledger.journal_id
    attempt: Callable[[uuid.UUID], Coroutine[Any, Any, None]]
    if verb == "post":
        entry_id, attempt = await books.draft(journal_id, race.ledger.sale()), race.post_draft
    else:
        entry_id, attempt = await books.posted(journal_id, race.ledger.sale()), race.reverse
    assert await outcomes(attempt(entry_id), attempt(entry_id)) == ["done", "version_conflict"]
    numbers = JournalEntry.organization_id == race.organization_id, JournalEntry.number.is_not(None)
    counted = await race.values(func.count(), where=numbers[0] & numbers[1])
    assert counted == [(1 if verb == "post" else 2,)]


async def _period(race: Race) -> tuple[uuid.UUID, int, str]:
    period_id = await race.ledger.books.period_id()
    columns = AccountingPeriod.id, AccountingPeriod.version, AccountingPeriod.status
    [period] = await race.values(*columns, where=AccountingPeriod.id == period_id)
    found: tuple[uuid.UUID, int, str] = period
    return found


async def test_locking_a_period_waits_for_an_entry_being_posted_into_it(race: Race) -> None:
    """Once it is locked, nothing more appears in it (I-5)."""
    period_id, version, _ = await _period(race)
    async with race.sessions() as posting:
        await race.post_in(posting, SourceRef("crm.deal", uuid.uuid7()))
        locking = asyncio.create_task(outcomes(race.switch_period(period_id, version, lock=True)))
        await until_someone_waits(posting)
        assert (await _period(race))[2] == "open"
        await posting.commit()
    assert await locking == ["done"]
    assert (await _period(race))[2] == "locked"


async def test_an_entry_waits_for_a_period_being_locked(race: Race) -> None:
    """And is then refused."""
    entry_id = await race.ledger.books.draft(race.ledger.journal_id, race.ledger.sale())
    period_id, _, _ = await _period(race)
    async with race.sessions() as locking:
        statement = select(AccountingPeriod).where(AccountingPeriod.id == period_id)
        period = (await locking.execute(statement.with_for_update())).scalar_one()
        posting = asyncio.create_task(outcomes(race.post_draft(entry_id)))
        await until_someone_waits(locking)
        period.status, period.locked_at = "locked", period.created_at
        await locking.commit()
    assert await posting == ["period_locked"]
    [entry] = await race.values(JournalEntry.status, where=JournalEntry.id == entry_id)
    assert entry == (EntryStatus.DRAFT,)


async def test_a_period_is_read_anew_when_posting(race: Race) -> None:
    """Not as the session saw it before somebody locked it."""
    period_id, version, _ = await _period(race)
    async with race.sessions() as session:
        seen = await session.get_one(AccountingPeriod, period_id)
        await session.commit()
        await race.switch_period(period_id, version, lock=True)
        assert seen.status == "open"
        with pytest.raises(AppError) as refused:
            await race.post_in(session, SourceRef("crm.deal", uuid.uuid7()))
    assert refused.value.code == "period_locked"


async def test_an_account_stays_usable_until_the_entry_using_it_is_posted(race: Race) -> None:
    """The check at posting still holds when the entry is committed. Here its lines were saved
    before, so no foreign key holds their accounts."""
    account_id = race.ledger.bank_id
    entry_id = await race.ledger.books.draft(race.ledger.journal_id, race.ledger.sale())
    async with race.sessions() as posting:
        entry = await posting.get_one(JournalEntry, entry_id)
        written = select(JournalLine).where(JournalLine.journal_entry_id == entry_id)
        lines = (await posting.execute(written)).scalars().all()
        await PostingService(posting, race.organization_id).post(entry, lines, race.user_id)
        switching = asyncio.create_task(outcomes(race.deactivate(account_id)))
        await until_someone_waits(posting)
        assert await race.values(Account.status, where=Account.id == account_id) == [("active",)]
        await posting.commit()
    assert await switching == ["done"]


async def test_two_first_journals_make_one_default(race: Race) -> None:
    assert await outcomes(race.create_journal("S1"), race.create_journal("S2")) == ["done", "done"]
    mine = (Journal.organization_id == race.organization_id) & (Journal.journal_type == "sales")
    rows = await race.values(Journal.is_default, where=mine)
    assert sorted(rows) == [(False,), (True,)]
