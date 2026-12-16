"""Races, with real commits on separate connections (D-103).

These tests commit for real, so they delete what they create. The audit trail stays: it is
append-only.
"""

import asyncio
import uuid
from collections.abc import AsyncIterator, Coroutine
from dataclasses import dataclass
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.core.exceptions import AppError
from app.core.permissions import AccessContext, Grant
from app.core.security import Principal
from app.main import build_registry
from app.modules.access.tests.factories import AccessFactories
from app.modules.approvals.tests.support import Person, Staff
from app.modules.attendance.models import ScheduleAssignment, Shift
from app.modules.attendance.permissions import SCHEDULES_MANAGE
from app.modules.attendance.schemas.assignments import ScheduleAssignmentCreate
from app.modules.attendance.schemas.shifts import ShiftUpdate
from app.modules.attendance.schemas.work_schedules import ScheduledDay, WorkScheduleUpdate
from app.modules.attendance.services.schedule_assignments import ScheduleAssignmentService
from app.modules.attendance.services.setup import lock_setup
from app.modules.attendance.services.shifts import ShiftService
from app.modules.attendance.services.work_schedules import WorkScheduleService
from app.modules.attendance.tests.support import MODULES, Workforce, day
from app.modules.organizations.interface import BusinessLocation
from app.shared.services.scope import DataScope
from app.shared.services.usage import lock_usage
from tests.support.access import GrantTable
from tests.support.locks import until_someone_waits
from tests.support.purge import purge


@dataclass(frozen=True)
class Race:
    sessions: async_sessionmaker[AsyncSession]
    organization_id: uuid.UUID
    person: Person
    weeks: tuple[uuid.UUID, uuid.UUID]
    night_id: uuid.UUID
    early_id: uuid.UUID
    plan_id: uuid.UUID
    location_id: uuid.UUID

    def access(self) -> AccessContext:
        async def everything(permission: str) -> Grant:
            return Grant(permission, DataScope.ORGANIZATION)

        grant = Grant(SCHEDULES_MANAGE, DataScope.ORGANIZATION)
        principal = Principal(self.person.user_id)
        return AccessContext(principal, self.organization_id, grant, everything)

    async def assign(self, schedule_id: uuid.UUID, first: int, **values: Any) -> None:
        payload = ScheduleAssignmentCreate(
            employee_ids=[self.person.employee_id],
            work_schedule_id=schedule_id,
            starts_on=day(first),
            **values,
        )
        async with self.sessions() as session:
            await ScheduleAssignmentService(session, self.access()).assign(payload)

    def given(self, schedule_id: uuid.UUID, first: int) -> ScheduleAssignment:
        """As the service leaves it."""
        return ScheduleAssignment(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            employee_id=self.person.employee_id,
            work_schedule_id=schedule_id,
            starts_on=day(first),
        )


@pytest.fixture
async def race(db_engine: AsyncEngine) -> AsyncIterator[Race]:
    """A schedule with a night until 06:00 on its first day, and nothing on its second."""
    build_registry(MODULES)
    sessions = async_sessionmaker(db_engine, expire_on_commit=False, autoflush=False)
    factories = AccessFactories()
    async with sessions() as setup:
        org = await factories.organization_with_access(setup)
        workforce = Workforce(setup, Staff(setup, factories, org), GrantTable())
        person = await workforce.person()
        weeks = (await workforce.week(), await workforce.week())
        night = await workforce.shift("20:00", "06:00")
        early = await workforce.shift("06:00", "14:00")
        plan = await workforce.schedule({1: night})
    location_id = org.business_location_id
    try:
        yield Race(sessions, org.organization_id, person, weeks, night, early, plan, location_id)
    finally:
        await purge(sessions, org.organization_id, [org.user_id, person.user_id])


async def outcomes(*attempts: Coroutine[Any, Any, None]) -> list[str]:
    """Each attempt's error code, or `done`, sorted."""
    results = await asyncio.gather(*attempts, return_exceptions=True)
    unexpected = [
        r for r in results if isinstance(r, BaseException) and not isinstance(r, AppError)
    ]
    assert not unexpected, unexpected
    return sorted(str(r.code) if isinstance(r, AppError) else "done" for r in results)


async def schedules_of(race: Race) -> list[Any]:
    async with race.sessions() as session:
        records: Any = None
        workforce = Workforce(session, Staff(session, AccessFactories(), records), GrantTable())
        return await workforce.schedules_of(race.person)


async def test_the_second_of_two_schedules_replaces_the_first(race: Race) -> None:
    """It doesn't fail on the exclusion constraint: it waits, and sees what the first one did."""
    first, second = race.weeks
    async with race.sessions() as editor:
        await lock_setup(editor, race.organization_id)
        waiting = asyncio.create_task(outcomes(race.assign(second, 0)))
        await until_someone_waits(editor)
        editor.add(race.given(first, 0))
        await editor.commit()
    assert await waiting == ["done"]
    assert await schedules_of(race) == [(day(0), None, second)]


async def test_a_schedule_is_taken_back_after_what_changes_it(race: Race) -> None:
    """Its row may be gone, or have other days, once the change before it is committed."""
    given = race.given(race.weeks[0], 0)
    async with race.sessions() as session:
        session.add(given)
        await session.commit()

    async def take_back() -> None:
        async with race.sessions() as session:
            await ScheduleAssignmentService(session, race.access()).delete(given.id)

    async with race.sessions() as editor:
        await lock_setup(editor, race.organization_id)
        waiting = asyncio.create_task(outcomes(take_back()))
        await until_someone_waits(editor)
        await editor.delete(await editor.get_one(ScheduleAssignment, given.id))
        await editor.commit()
    assert await waiting == ["not_found"]


async def test_new_hours_wait_for_a_schedule_being_changed(race: Race) -> None:
    """Each is fine without the other, and together the two shifts would overlap."""

    async def longer_night() -> None:
        async with race.sessions() as session:
            payload = ShiftUpdate(version=1, end_time="07:00")
            await ShiftService(session, race.access()).update(race.night_id, payload)

    async def early_next_day() -> None:
        async with race.sessions() as session:
            days = [
                ScheduledDay(day=number, shift_id=shift_id)
                for number, shift_id in ((1, race.night_id), (2, race.early_id))
            ]
            payload = WorkScheduleUpdate(version=1, days=days)
            await WorkScheduleService(session, race.access()).update(race.plan_id, payload)

    result = await outcomes(longer_night(), early_next_day())
    assert result == ["attendance.shifts_overlap", "done"]


async def test_changes_wait_before_they_lock_any_row(race: Race) -> None:
    """Whoever holds the setup may still touch the shift, so two changes can't wait for each
    other."""

    async def rename() -> None:
        async with race.sessions() as session:
            payload = ShiftUpdate(version=1, name_en="Renamed")
            await ShiftService(session, race.access()).update(race.night_id, payload)

    async with race.sessions() as editor:
        await lock_setup(editor, race.organization_id)
        waiting = asyncio.create_task(outcomes(rename()))
        await until_someone_waits(editor)
        await editor.get_one(Shift, race.night_id, with_for_update={"nowait": True})
        await editor.commit()
    assert await waiting == ["done"]


async def test_a_location_being_closed_gets_nobody_new(race: Race) -> None:
    async with race.sessions() as editor:
        await lock_usage(editor, race.organization_id)
        assigning = race.assign(race.weeks[0], 0, business_location_id=race.location_id)
        waiting = asyncio.create_task(outcomes(assigning))
        await until_someone_waits(editor)
        location = await editor.get_one(BusinessLocation, race.location_id)
        location.status = "inactive"
        await editor.commit()
    assert await waiting == ["validation_error"]
    assert await schedules_of(race) == []
