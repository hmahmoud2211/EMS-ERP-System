"""Races over an employee's day, with real commits on separate connections (D-104).

These tests commit for real, so they delete what they create. The audit trail stays: it is
append-only.
"""

import asyncio
import uuid
from collections.abc import AsyncIterator, Coroutine
from dataclasses import dataclass
from datetime import datetime
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.core.config import Settings
from app.core.exceptions import AppError
from app.core.permissions import Grant, Member
from app.core.security import Principal
from app.main import build_registry
from app.modules.access.tests.factories import AccessFactories
from app.modules.approvals.interface import lock_approval
from app.modules.approvals.tests.support import Person, Staff
from app.modules.attendance.enums import LocationUse
from app.modules.attendance.models import CORRECTION
from app.modules.attendance.schemas.checks import CheckIn, CheckOut
from app.modules.attendance.schemas.requests import (
    AttendanceCorrectionCreate,
    AttendanceRequestCancel,
)
from app.modules.attendance.services.attendance_settings import settings_of
from app.modules.attendance.services.checks import CheckService
from app.modules.attendance.services.closing import close_days
from app.modules.attendance.services.corrections import CorrectionService
from app.modules.attendance.services.location_checks import LocationChecks
from app.modules.attendance.services.record_keeping import RecordKeeper, lock_employee
from app.modules.attendance.tests.support import MODULES, Workforce, at, day
from app.modules.attendance.tests.timeclock import Timeclock
from app.modules.employees.interface import employees_in
from app.shared.registries import ModuleRegistry
from app.shared.services.jobs import JobContext
from app.shared.services.scope import DataScope, OrgScope
from tests.support.access import GrantTable
from tests.support.locks import until_someone_waits
from tests.support.purge import purge


@dataclass(frozen=True)
class Race:
    sessions: async_sessionmaker[AsyncSession]
    registry: ModuleRegistry
    organization_id: uuid.UUID
    person: Person

    def member(self) -> Member:
        async def nothing(permission: str) -> Grant | None:
            return None

        return Member(Principal(self.person.user_id), self.organization_id, nothing)

    async def check(self, session: AsyncSession, action: str, now: datetime) -> None:
        settings = await settings_of(session, self.organization_id)
        keeper = RecordKeeper(session, self.organization_id, settings, now)
        scope = OrgScope(self.organization_id, DataScope.ORGANIZATION)
        employed = await employees_in(session, scope, [self.person.employee_id])
        checks = CheckService(
            keeper,
            employed[self.person.employee_id],
            settings,
            LocationChecks(session, self.organization_id, LocationUse.OFF),
        )
        if action == "in":
            await checks.check_in(CheckIn())
        else:
            await checks.check_out(CheckOut())

    async def checked(self, action: str, now: datetime) -> None:
        async with self.sessions() as session:
            await self.check(session, action, now)

    def corrections(self, session: AsyncSession) -> CorrectionService:
        return CorrectionService(session, self.registry, self.member(), at("3 10:00"))

    async def status(self) -> str:
        async with self.sessions() as session:
            records: Any = None
            workforce = Workforce(session, Staff(session, AccessFactories(), records), GrantTable())
            clock: Any = None
            return (await Timeclock(clock, workforce).record(self.person)).status


@pytest.fixture
async def race(db_engine: AsyncEngine) -> AsyncIterator[Race]:
    """Somebody who works 08:00 to 16:00, and somebody who approves their corrections."""
    registry = build_registry(MODULES)
    sessions = async_sessionmaker(db_engine, expire_on_commit=False, autoflush=False)
    factories = AccessFactories()
    async with sessions() as setup:
        org = await factories.organization_with_access(setup)
        workforce = Workforce(setup, Staff(setup, factories, org), GrantTable())
        person, approver = await workforce.people(2)
        await workforce.assigned(person, await workforce.week(), day(-60))
        clock: Any = None
        await Timeclock(clock, workforce).approved_by(approver)
    try:
        yield Race(sessions, registry, org.organization_id, person)
    finally:
        users = [org.user_id, person.user_id, approver.user_id]
        await purge(sessions, org.organization_id, users)


async def outcomes(*attempts: Coroutine[Any, Any, Any]) -> list[str]:
    """Each attempt's error code, or `done`, sorted."""
    results = await asyncio.gather(*attempts, return_exceptions=True)
    unexpected = [
        r for r in results if isinstance(r, BaseException) and not isinstance(r, AppError)
    ]
    assert not unexpected, unexpected
    return sorted(str(r.code) if isinstance(r, AppError) else "done" for r in results)


async def test_checking_in_on_two_phones_at_once(race: Race) -> None:
    result = await outcomes(*(race.checked("in", at("0 08:00")) for _ in range(2)))
    assert result == ["attendance.already_checked_in", "done"]


async def test_the_job_waits_for_a_check_out(race: Race, settings: Settings) -> None:
    """It sees what arrived, and tells nobody that they forgot."""
    await race.checked("in", at("0 08:00"))
    context = JobContext(race.sessions, race.registry, settings)
    async with race.sessions() as editor:
        await lock_employee(editor, race.person.employee_id)
        waiting = asyncio.create_task(close_days(context, at("1 12:00")))
        await until_someone_waits(editor)
        await race.check(editor, "out", at("0 16:00"))
    assert await waiting == 1
    assert await race.status() == "present"


async def test_two_corrections_of_a_day_at_once(race: Race) -> None:
    payload = AttendanceCorrectionCreate(work_date=day(0), stays=[], reason="Synthetic")

    async def ask() -> None:
        async with race.sessions() as session:
            await race.corrections(session).create(payload)

    assert await outcomes(ask(), ask()) == ["attendance.request_open", "done"]


async def test_the_approval_is_locked_before_the_employee(race: Race) -> None:
    """An approver's decision takes them in that order, so the two never wait for each other."""
    payload = AttendanceCorrectionCreate(work_date=day(0), stays=[], reason="Synthetic")
    async with race.sessions() as session:
        asked = await race.corrections(session).create(payload)

    async def withdraw() -> None:
        async with race.sessions() as session:
            cancel = AttendanceRequestCancel(version=asked.version)
            await race.corrections(session).cancel(asked.id, cancel)

    async with race.sessions() as approver:
        await lock_approval(approver, race.organization_id, CORRECTION, asked.id)
        waiting = asyncio.create_task(outcomes(withdraw()))
        await until_someone_waits(approver)
        await lock_employee(approver, race.person.employee_id)
        await approver.commit()
    assert await waiting == ["done"]
