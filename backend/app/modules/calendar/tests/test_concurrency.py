"""Races, with real commits on separate connections (D-093).

These tests commit for real, so they delete what they create. The audit trail stays: it is
append-only.
"""

import asyncio
import uuid
from collections.abc import AsyncIterator, Coroutine
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.core.config import Settings
from app.core.exceptions import AppError
from app.core.permissions import AccessContext, Grant
from app.core.security import Principal
from app.modules.access.tests.factories import AccessFactories
from app.modules.approvals.tests.support import Person, Staff
from app.modules.calendar.enums import AttendeeResponse, EventStatus
from app.modules.calendar.models import CalendarEvent, WorkCalendar, WorkCalendarBranch
from app.modules.calendar.permissions import WORK_CALENDARS_MANAGE
from app.modules.calendar.schemas.events import EventAnswer
from app.modules.calendar.schemas.work_calendars import WorkCalendarCreate, WorkingHours
from app.modules.calendar.services.events import EventService
from app.modules.calendar.services.reminders import remind_of_events
from app.modules.calendar.services.work_calendars import WorkCalendarService
from app.modules.calendar.tests.support import Agenda, ahead
from app.shared.registries import ModuleRegistry
from app.shared.services.jobs import JobContext
from app.shared.services.scope import DataScope
from tests.support.access import GrantTable
from tests.support.locks import until_someone_waits
from tests.support.purge import purge


@dataclass(frozen=True)
class Race:
    sessions: async_sessionmaker[AsyncSession]
    registry: ModuleRegistry
    organization_id: uuid.UUID
    branch_id: uuid.UUID
    guest: Person
    event_id: uuid.UUID

    def access(self) -> AccessContext:
        async def everything(permission: str) -> Grant:
            return Grant(permission, DataScope.ORGANIZATION)

        grant = Grant(WORK_CALENDARS_MANAGE, DataScope.ORGANIZATION)
        return AccessContext(Principal(self.guest.user_id), self.organization_id, grant, everything)

    def locked_event(self) -> Any:
        return select(CalendarEvent).where(CalendarEvent.id == self.event_id).with_for_update()


@pytest.fixture
async def race(db_engine: AsyncEngine, registry: ModuleRegistry) -> AsyncIterator[Race]:
    """An organization without a work calendar, and an event with one guest, committed."""
    sessions = async_sessionmaker(db_engine, expire_on_commit=False, autoflush=False)
    factories = AccessFactories()
    async with sessions() as setup:
        org = await factories.organization_with_access(setup)
        agenda = Agenda(setup, Staff(setup, factories, org), GrantTable())
        organizer, guest = await agenda.people(2)
        event_id = await agenda.event(organizer, guest, remind_minutes_before=60)
    try:
        yield Race(sessions, registry, org.organization_id, org.branch_id, guest, event_id)
    finally:
        people = [org.user_id, organizer.user_id, guest.user_id]
        await purge(sessions, org.organization_id, people)


async def outcomes(*attempts: Coroutine[Any, Any, None]) -> list[str]:
    """Each attempt's error code, or `done`, sorted."""
    results = await asyncio.gather(*attempts, return_exceptions=True)
    unexpected = [
        r for r in results if isinstance(r, BaseException) and not isinstance(r, AppError)
    ]
    assert not unexpected, unexpected
    return sorted(str(r.code) if isinstance(r, AppError) else "done" for r in results)


async def create_calendar(race: Race, *branch_ids: uuid.UUID) -> None:
    async with race.sessions() as session:
        day = WorkingHours(weekday=1, start_time="09:00", end_time="17:00")
        payload = WorkCalendarCreate(
            name_en="Synthetic calendar", days=[day], branch_ids=list(branch_ids)
        )
        await WorkCalendarService(session, race.access()).create(payload)


async def test_two_first_calendars_make_one_default(race: Race) -> None:
    assert await outcomes(create_calendar(race), create_calendar(race)) == ["done", "done"]
    async with race.sessions() as session:
        statement = (
            select(WorkCalendar.is_default, func.count())
            .where(WorkCalendar.organization_id == race.organization_id)
            .group_by(WorkCalendar.is_default)
        )
        counts = {row[0]: row[1] for row in await session.execute(statement)}
    assert counts == {True: 1, False: 1}


async def test_two_calendars_never_share_a_branch(race: Race) -> None:
    attempts = [create_calendar(race, race.branch_id) for _ in range(2)]
    assert await outcomes(*attempts) == ["done", "duplicate_record"]
    async with race.sessions() as session:
        statement = select(func.count()).where(WorkCalendarBranch.branch_id == race.branch_id)
        assert (await session.execute(statement)).scalar_one() == 1


async def test_an_answer_waits_for_whoever_is_cancelling(race: Race) -> None:
    async def answer() -> None:
        async with race.sessions() as session:
            service = EventService(session, race.registry, race.access())
            await service.answer(race.event_id, EventAnswer(response=AttendeeResponse.ACCEPTED))

    async with race.sessions() as editor:
        event = (await editor.execute(race.locked_event())).scalar_one()
        waiting = asyncio.create_task(outcomes(answer()))
        await until_someone_waits(editor)
        event.status = EventStatus.CANCELLED
        await editor.commit()
    assert await waiting == ["invalid_state_transition"]


async def test_the_reminder_job_skips_an_event_somebody_is_changing(
    race: Race, settings: Settings
) -> None:
    """It comes back for it a minute later."""
    context = JobContext(race.sessions, race.registry, settings)
    due = ahead() - timedelta(minutes=30)
    async with race.sessions() as editor:
        event = (await editor.execute(race.locked_event())).scalar_one()
        async with asyncio.timeout(10):
            assert await remind_of_events(context, due) == 0
        event.title = "Changed meanwhile"
        await editor.commit()
    assert await remind_of_events(context, due) == 1
    async with race.sessions() as session:
        event = await session.get_one(CalendarEvent, race.event_id)
        assert (event.title, event.version) == ("Changed meanwhile", 2)
