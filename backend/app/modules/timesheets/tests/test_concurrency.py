"""Races over a week, with real commits on separate connections (D-109).

These tests commit for real, so they delete what they create. The audit trail stays: it is
append-only.
"""

import asyncio
import uuid
from collections.abc import AsyncIterator, Coroutine
from dataclasses import dataclass
from typing import Any

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.core.exceptions import AppError
from app.core.permissions import AccessContext, Grant, Member
from app.core.security import Principal
from app.main import build_registry
from app.modules.access.tests.factories import AccessFactories
from app.modules.approvals.interface import lock_approval
from app.modules.approvals.tests.support import Person, Staff
from app.modules.attendance.tests.support import at, day
from app.modules.calendar.tests.support import Agenda
from app.modules.employees.interface import own_record
from app.modules.timesheets.models import TIMESHEET, Timesheet
from app.modules.timesheets.permissions import ACTIVITIES_MANAGE, REOPEN
from app.modules.timesheets.schemas.settings import TimesheetSettingsUpdate
from app.modules.timesheets.schemas.sheets import (
    TimesheetReopen,
    TimesheetSave,
    TimesheetSubmit,
    TimesheetWithdraw,
)
from app.modules.timesheets.services.own_weeks import OwnWeeks
from app.modules.timesheets.services.reopening import reopen
from app.modules.timesheets.services.setup import lock_employee, lock_setup
from app.modules.timesheets.services.timesheet_settings import replace_settings
from app.modules.timesheets.services.timesheets import TimesheetService
from app.modules.timesheets.tests.support import MODULES, Office, switched_on, worked
from app.shared.registries import ModuleRegistry
from app.shared.services.scope import DataScope
from tests.support.access import GrantTable
from tests.support.locks import until_someone_waits
from tests.support.purge import purge

NOW = at("4 17:00")


@dataclass(frozen=True)
class Race:
    sessions: async_sessionmaker[AsyncSession]
    registry: ModuleRegistry
    organization_id: uuid.UUID
    person: Person
    hr: Person
    activity: uuid.UUID

    def member(self) -> Member:
        async def nothing(permission: str) -> Grant | None:
            return None

        return Member(Principal(self.person.user_id), self.organization_id, nothing)

    def access(self, permission: str) -> AccessContext:
        grant = Grant(permission, DataScope.ORGANIZATION)
        return AccessContext(Principal(self.hr.user_id), self.organization_id, grant)

    async def save(self, minutes: int, version: int | None = None) -> None:
        async with self.sessions() as session:
            await self.save_in(session, minutes, version)

    async def save_in(
        self, session: AsyncSession, minutes: int, version: int | None = None
    ) -> None:
        entries = [worked(self.activity, 0, minutes)]
        payload = TimesheetSave.model_validate({"version": version, "entries": entries})
        own = await own_record(session, self.member())
        await OwnWeeks(session, own, NOW).save(day(0), payload)

    def timesheets(self, session: AsyncSession) -> TimesheetService:
        return TimesheetService(session, self.registry, self.member(), NOW)

    async def submit(self, sheet: Timesheet) -> None:
        async with self.sessions() as session:
            payload = TimesheetSubmit(version=sheet.version)
            await self.timesheets(session).submit(sheet.id, payload)

    async def withdraw(self, sheet: Timesheet) -> None:
        async with self.sessions() as session:
            payload = TimesheetWithdraw(version=sheet.version)
            await self.timesheets(session).withdraw(sheet.id, payload)

    async def reopen(self, sheet: Timesheet) -> None:
        async with self.sessions() as session:
            payload = TimesheetReopen(version=sheet.version, reason="Synthetic")
            await reopen(session, self.access(REOPEN), sheet.id, payload)

    async def choose(self, week_start: int) -> None:
        async with self.sessions() as session:
            payload = TimesheetSettingsUpdate(week_start=week_start)
            await replace_settings(session, self.access(ACTIVITIES_MANAGE), payload, NOW)

    async def sheet(self) -> Timesheet:
        async with self.sessions() as session:
            statement = select(Timesheet).where(Timesheet.employee_id == self.person.employee_id)
            return (await session.execute(statement)).scalar_one()

    async def approved(self) -> Timesheet:
        await self.save(60)
        await self.submit(await self.sheet())
        async with self.sessions() as decider:
            sheet = await decider.get_one(Timesheet, (await self.sheet()).id)
            sheet.status = "approved"
            await decider.commit()
        return await self.sheet()


@pytest.fixture
async def race(db_engine: AsyncEngine) -> AsyncIterator[Race]:
    """Somebody who fills in a week, and who approves it."""
    registry = build_registry(MODULES)
    switched_on(registry)
    sessions = async_sessionmaker(db_engine, expire_on_commit=False, autoflush=False)
    factories = AccessFactories()
    async with sessions() as setup:
        org = await factories.organization_with_access(setup)
        agenda = Agenda(setup, Staff(setup, factories, org), GrantTable())
        client: Any = None
        office = Office(client, agenda)
        person, approver, hr = await agenda.people(3)
        await office.approved_by(approver)
        activity = await office.activity()
    try:
        yield Race(sessions, registry, org.organization_id, person, hr, activity)
    finally:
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


async def test_a_week_begins_once(race: Race) -> None:
    """Two devices save the first entries of the same week."""
    assert await outcomes(race.save(60), race.save(90)) == ["done", "version_conflict"]
    await race.sheet()


async def test_the_same_draft_sent_twice_at_once(race: Race) -> None:
    assert await outcomes(race.save(60), race.save(60)) == ["done", "done"]
    assert (await race.sheet()).version == 1


async def test_a_sheet_is_sent_once(race: Race) -> None:
    await race.save(60)
    sheet = await race.sheet()
    result = await outcomes(race.submit(sheet), race.submit(sheet))
    assert result == ["done", "version_conflict"]
    assert (await race.sheet()).number == "TSH-2027-00001"


async def test_what_is_saved_while_it_is_sent_is_refused(race: Race) -> None:
    """Its approver sees what was sent."""
    await race.save(60)
    sheet = await race.sheet()
    async with race.sessions() as sender:
        await lock_employee(sender, race.person.employee_id)
        waiting = asyncio.create_task(outcomes(race.save(90, sheet.version)))
        await until_someone_waits(sender)
        payload = TimesheetSubmit(version=sheet.version)
        await race.timesheets(sender).submit(sheet.id, payload)
    assert await waiting == ["invalid_state_transition"]


async def test_the_day_a_week_begins_and_its_first_sheet(race: Race) -> None:
    """Whichever comes first, the sheet is for a week as the organization counts them."""
    async with race.sessions() as chooser:
        await lock_setup(chooser, race.organization_id)
        waiting = asyncio.create_task(outcomes(race.save(60)))
        await until_someone_waits(chooser)
        payload = TimesheetSettingsUpdate(week_start=6)
        await replace_settings(chooser, race.access(ACTIVITIES_MANAGE), payload, NOW)
    assert await waiting == ["done"]
    assert (await race.sheet()).week_starts_on == day(-1)
    assert await outcomes(race.choose(7)) == ["timesheets.week_in_use"]


async def test_the_day_a_week_begins_waits_for_a_first_sheet(race: Race) -> None:
    async with race.sessions() as saver:
        await lock_setup(saver, race.organization_id)
        waiting = asyncio.create_task(outcomes(race.choose(6)))
        await until_someone_waits(saver)
        await race.save_in(saver, 60)
    assert await waiting == ["timesheets.week_in_use"]
    assert (await race.sheet()).week_starts_on == day(0)


async def test_the_approval_is_locked_before_the_employee(race: Race) -> None:
    """An approver's decision takes them in that order, so the two never wait for each other."""
    await race.save(60)
    await race.submit(await race.sheet())
    sheet = await race.sheet()
    changes: tuple[Coroutine[Any, Any, None], ...] = (race.save(90), race.withdraw(sheet))
    for change, result in zip(changes, ("invalid_state_transition", "done"), strict=True):
        async with race.sessions() as approver:
            await lock_approval(approver, race.organization_id, TIMESHEET, sheet.id)
            waiting = asyncio.create_task(outcomes(change))
            await until_someone_waits(approver)
            await lock_employee(approver, race.person.employee_id)
            await approver.commit()
        assert await waiting == [result]


async def test_a_sheet_is_opened_again_after_what_else_goes_on_with_it(race: Race) -> None:
    sheet = await race.approved()
    async with race.sessions() as other:
        await lock_employee(other, race.person.employee_id)
        waiting = asyncio.create_task(outcomes(race.reopen(sheet)))
        await until_someone_waits(other)
        await other.commit()
    assert await waiting == ["done"]


async def test_a_sheet_is_opened_again_once(race: Race) -> None:
    sheet = await race.approved()
    result = await outcomes(race.reopen(sheet), race.reopen(sheet))
    assert result in (["done", "version_conflict"], ["done", "not_found"])
    async with race.sessions() as session:
        count = select(func.count()).select_from(Timesheet).where(Timesheet.status == "draft")
        statement = count.where(Timesheet.organization_id == race.organization_id)
        assert (await session.execute(statement)).scalar_one() == 1
