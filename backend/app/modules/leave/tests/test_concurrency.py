"""Races over a balance, with real commits on separate connections (D-107).

These tests commit for real, so they delete what they create. The audit trail stays: it is
append-only.
"""

import asyncio
import uuid
from collections.abc import AsyncIterator, Coroutine
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

import pytest
from sqlalchemy import create_engine, delete, func, pool, select, text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.core.config import Settings
from app.core.exceptions import AppError
from app.core.permissions import AccessContext, Grant, Member
from app.core.security import Principal
from app.main import build_registry
from app.modules.access.tests.factories import AccessFactories
from app.modules.approvals.interface import lock_approval
from app.modules.approvals.tests.support import Person, Staff
from app.modules.attendance.tests.support import Workforce, at, day
from app.modules.leave.models import LEAVE_REQUEST, LeaveLedgerEntry, LeaveRequest
from app.modules.leave.permissions import BALANCES_ADJUST
from app.modules.leave.schemas.balances import LeaveAdjustmentCreate
from app.modules.leave.schemas.requests import LeaveRequestCancel, LeaveRequestCreate
from app.modules.leave.services.adjustments import adjust
from app.modules.leave.services.following import follow_rules
from app.modules.leave.services.requests import LeaveRequestService
from app.modules.leave.services.setup import lock_employees
from app.modules.leave.tests.desk import MODULES, NEW_YEAR, Desk, switched_on
from app.shared.registries import ModuleRegistry
from app.shared.services.jobs import JobContext
from app.shared.services.scope import DataScope
from tests.support.access import GrantTable
from tests.support.database import DatabaseUrls
from tests.support.locks import until_someone_waits
from tests.support.purge import purge

NOW = at("0 10:00")


def empty_ledger(database: DatabaseUrls, organization_id: uuid.UUID) -> None:
    """Deletes one organization's entries, as the owner of the table, in one transaction."""
    engine = create_engine(database.owner_url, poolclass=pool.NullPool)
    table = LeaveLedgerEntry.__tablename__
    with engine.begin() as connection:
        connection.execute(text(f"ALTER TABLE {table} DISABLE TRIGGER USER"))
        of_it = LeaveLedgerEntry.organization_id == organization_id
        connection.execute(delete(LeaveLedgerEntry).where(of_it))
        connection.execute(text(f"ALTER TABLE {table} ENABLE TRIGGER USER"))
    engine.dispose()


@dataclass(frozen=True)
class Race:
    sessions: async_sessionmaker[AsyncSession]
    registry: ModuleRegistry
    context: JobContext
    organization_id: uuid.UUID
    person: Person
    hr: Person
    annual: uuid.UUID

    def member(self) -> Member:
        async def nothing(permission: str) -> Grant | None:
            return None

        return Member(Principal(self.person.user_id), self.organization_id, nothing)

    def requests(self, session: AsyncSession) -> LeaveRequestService:
        return LeaveRequestService(session, self.registry, self.member(), NOW)

    async def ask(self, first: int, last: int) -> LeaveRequest:
        payload = LeaveRequestCreate(
            leave_type_id=self.annual, starts_on=day(first), ends_on=day(last)
        )
        async with self.sessions() as session:
            return await self.requests(session).create(payload)

    async def follow(self) -> int:
        return await follow_rules(self.context, NOW)

    async def balance(self) -> Decimal:
        total = select(func.sum(LeaveLedgerEntry.days)).where(
            LeaveLedgerEntry.employee_id == self.person.employee_id
        )
        async with self.sessions() as session:
            return await session.scalar(total) or Decimal(0)


@pytest.fixture
async def race(
    db_engine: AsyncEngine, test_database: DatabaseUrls, settings: Settings
) -> AsyncIterator[Race]:
    """Somebody with three days of leave that a job still has to give, and who approves it."""
    registry = build_registry(MODULES)
    switched_on(registry)
    sessions = async_sessionmaker(db_engine, expire_on_commit=False, autoflush=False)
    context = JobContext(sessions, registry, settings)
    factories = AccessFactories()
    async with sessions() as setup:
        org = await factories.organization_with_access(setup)
        workforce = Workforce(setup, Staff(setup, factories, org), GrantTable())
        client: Any = None
        desk = Desk(client, workforce, context)
        person, approver = await desk.person(), await workforce.person()
        hr = await workforce.person()
        await desk.approved_by(approver)
        annual = await desk.leave_type()
        await desk.policy(annual, 3)
    try:
        yield Race(sessions, registry, context, org.organization_id, person, hr, annual)
    finally:
        empty_ledger(test_database, org.organization_id)
        users = [org.user_id, person.user_id, approver.user_id, hr.user_id]
        await purge(sessions, org.organization_id, users)


async def outcomes(*attempts: Coroutine[Any, Any, Any]) -> list[str]:
    """Each attempt's error code, or `done`, sorted."""
    results = await asyncio.gather(*attempts, return_exceptions=True)
    unexpected = [
        r for r in results if isinstance(r, BaseException) and not isinstance(r, AppError)
    ]
    assert not unexpected, unexpected
    return sorted(str(r.code) if isinstance(r, AppError) else "done" for r in results)


async def test_the_last_days_are_only_asked_for_once(race: Race) -> None:
    """Three days: two requests of two days each, on two phones."""
    await race.follow()
    result = await outcomes(race.ask(7, 8), race.ask(14, 15))
    assert result == ["done", "leave.insufficient_balance"]


async def test_the_same_days_are_only_asked_for_once(race: Race) -> None:
    await race.follow()
    assert await outcomes(race.ask(7, 7), race.ask(7, 7)) == ["done", "leave.overlap"]


async def test_two_jobs_give_the_days_once(race: Race) -> None:
    await asyncio.gather(race.follow(), race.follow())
    assert await race.balance() == 3


async def test_the_job_waits_for_whatever_changes_a_balance(race: Race) -> None:
    async with race.sessions() as editor:
        await lock_employees(editor, [race.person.employee_id])
        waiting = asyncio.create_task(race.follow())
        await until_someone_waits(editor)
        await editor.commit()
    assert await waiting > 0
    assert await race.balance() == 3


async def test_days_taken_away_while_leave_is_asked_for(race: Race) -> None:
    """Whichever comes first, the request never counts on days that are gone."""
    await race.follow()

    async def everything(permission: str) -> Grant:
        return Grant(permission, DataScope.ORGANIZATION)

    payload = LeaveAdjustmentCreate(
        employee_id=race.person.employee_id,
        leave_type_id=race.annual,
        effective_on=NEW_YEAR,
        days=Decimal(-2),
        reason="Synthetic",
    )
    grant = Grant(BALANCES_ADJUST, DataScope.ORGANIZATION)
    access = AccessContext(Principal(race.hr.user_id), race.organization_id, grant, everything)
    async with race.sessions() as editor:
        await lock_employees(editor, [race.person.employee_id])
        waiting = asyncio.create_task(outcomes(race.ask(7, 8)))
        await until_someone_waits(editor)
        await adjust(editor, access, payload, NOW)
    assert await waiting == ["leave.insufficient_balance"]


async def test_the_approval_is_locked_before_the_employee(race: Race) -> None:
    """An approver's decision takes them in that order, so the two never wait for each other."""
    await race.follow()
    asked = await race.ask(7, 7)

    async def withdraw() -> None:
        async with race.sessions() as session:
            cancel = LeaveRequestCancel(version=asked.version)
            await race.requests(session).cancel(asked.id, cancel)

    async with race.sessions() as approver:
        await lock_approval(approver, race.organization_id, LEAVE_REQUEST, asked.id)
        waiting = asyncio.create_task(outcomes(withdraw()))
        await until_someone_waits(approver)
        await lock_employees(approver, [race.person.employee_id])
        await approver.commit()
    assert await waiting == ["done"]
