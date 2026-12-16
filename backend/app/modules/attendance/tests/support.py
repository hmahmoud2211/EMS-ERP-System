"""Test support for attendance: one organization's shifts, schedules, and who works them (D-103).

It builds on the calendar's `Agenda`, whose people are employees who joined on 2026-01-04, and
whose work calendars and holidays decide a day when nothing else does. Records are made directly,
as the services would leave them. Everything is synthetic: the hours are nobody's policy.
"""

import uuid
from collections.abc import Collection, Mapping
from datetime import UTC, date, datetime, time, timedelta
from typing import Any, Final
from zoneinfo import ZoneInfo

import httpx
from sqlalchemy import select

from app.modules.approvals.tests.support import Person
from app.modules.attendance.enums import WorkMode
from app.modules.attendance.models import (
    ScheduleAssignment,
    Shift,
    ShiftAssignment,
    WorkSchedule,
    WorkScheduleDay,
)
from app.modules.attendance.permissions import PERMISSIONS
from app.modules.calendar.tests import support as calendar
from app.shared.registries import ModuleRegistry
from app.shared.services.configuration import FeatureFlagDefinition
from tests.support.access import Caller

MODULES: Final = (*calendar.MODULES, "attendance")
ALL_PERMISSIONS: Final = tuple(definition.code for definition in PERMISSIONS)
SHIFTS: Final = "/api/v1/shifts"
SCHEDULES: Final = "/api/v1/work-schedules"
SCHEDULE_ASSIGNMENTS: Final = "/api/v1/schedule-assignments"
SHIFT_ASSIGNMENTS: Final = "/api/v1/shift-assignments"
WORK_DAYS: Final = "/api/v1/work-days"
OWN_WORK_DAYS: Final = "/api/v1/me/work-days"
# Cairo is two hours ahead of UTC then.
SUNDAY: Final = date(2027, 3, 7)
# Two days on, two nights on, and four days off.
ROTA: Final = 8


def switched_on(registry: ModuleRegistry) -> None:
    """The module's flag starts off until Phase 3 passes its gate."""
    flag = FeatureFlagDefinition("module.attendance", default=True)
    registry.feature_flags[flag.key] = flag


def day(number: int) -> date:
    """`number` days after a Sunday, from 0."""
    return SUNDAY + timedelta(days=number)


def at(moment: str, zone: str = "Africa/Cairo") -> datetime:
    """`3 08:30` is 08:30 there on `day(3)`, in UTC."""
    number, clock = moment.split()
    local = datetime.combine(day(int(number)), time.fromisoformat(clock), tzinfo=ZoneInfo(zone))
    return local.astimezone(UTC)


class Workforce(calendar.Agenda):
    async def shift(self, start: str = "08:00", end: str = "16:00", **values: Any) -> uuid.UUID:
        self._sequence += 1
        number = self._sequence
        defaults = {"code": f"SHIFT{number:03d}", "name_en": f"Synthetic shift {number:03d}"}
        shift = Shift(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            start_time=time.fromisoformat(start),
            end_time=time.fromisoformat(end),
            **(defaults | values),
        )
        self.session.add(shift)
        await self.session.commit()
        return shift.id

    async def schedule(
        self,
        days: Mapping[int, uuid.UUID],
        modes: Mapping[int, WorkMode] | None = None,
        **values: Any,
    ) -> uuid.UUID:
        """Weekly, unless it gets a cycle. `modes` names the days not worked at the office."""
        self._sequence += 1
        number = self._sequence
        defaults = {"code": f"PLAN{number:03d}", "name_en": f"Synthetic schedule {number:03d}"}
        schedule = WorkSchedule(
            id=uuid.uuid7(), organization_id=self.organization_id, **(defaults | values)
        )
        self.session.add(schedule)
        await self.session.flush()
        self.session.add_all(
            WorkScheduleDay(
                organization_id=self.organization_id,
                work_schedule_id=schedule.id,
                day=number,
                shift_id=shift_id,
                work_mode=(modes or {}).get(number, WorkMode.OFFICE),
            )
            for number, shift_id in days.items()
        )
        await self.session.commit()
        return schedule.id

    async def week(self, weekdays: Collection[int] = calendar.WEEK, **values: Any) -> uuid.UUID:
        """A weekly schedule with one shift, 08:00 to 16:00, on each of the weekdays."""
        return await self.schedule(dict.fromkeys(weekdays, await self.shift()), **values)

    async def rota(self, **values: Any) -> uuid.UUID:
        """`ROTA`, from the Sunday on: 12-hour shifts, holidays worked."""
        days, nights = await self.shift("08:00", "20:00"), await self.shift("20:00", "08:00")
        cycle: dict[str, Any] = {"cycle_days": ROTA, "cycle_starts_on": SUNDAY}
        terms = cycle | {"follows_holidays": False} | values
        return await self.schedule({1: days, 2: days, 3: nights, 4: nights}, **terms)

    async def assigned(
        self,
        person: Person,
        schedule_id: uuid.UUID,
        first: date,
        last: date | None = None,
        **v: Any,
    ) -> uuid.UUID:
        return await self._gives(
            ScheduleAssignment, person, first, last, work_schedule_id=schedule_id, **v
        )

    async def given(
        self,
        person: Person,
        shift_id: uuid.UUID | None,
        first: date,
        last: date | None = None,
        **values: Any,
    ) -> uuid.UUID:
        """For one day, unless it gets a last one."""
        mode = WorkMode.OFFICE if shift_id is not None else None
        terms = {"shift_id": shift_id, "work_mode": mode} | values
        return await self._gives(ShiftAssignment, person, first, last or first, **terms)

    async def _gives(
        self, model: Any, person: Person, first: date, last: date | None, **values: Any
    ) -> uuid.UUID:
        record_id = uuid.uuid7()
        self.session.add(
            model(
                id=record_id,
                organization_id=self.organization_id,
                employee_id=person.employee_id,
                starts_on=first,
                ends_on=last,
                **values,
            )
        )
        await self.session.commit()
        return record_id

    async def location(self, **values: Any) -> uuid.UUID:
        location = await self.staff.factories.locations.create(
            self.session, organization_id=self.organization_id, **values
        )
        location_id = location.id
        await self.session.commit()
        return location_id

    async def schedules_of(self, person: Person) -> list[tuple[date, date | None, uuid.UUID]]:
        """Each schedule they have, in order: its first day, its last, and which."""
        columns = (
            ScheduleAssignment.starts_on,
            ScheduleAssignment.ends_on,
            ScheduleAssignment.work_schedule_id,
        )
        statement = select(*columns).where(ScheduleAssignment.employee_id == person.employee_id)
        rows = await self.session.execute(statement.order_by(ScheduleAssignment.starts_on))
        return [(row[0], row[1], row[2]) for row in rows]

    async def shifts_of(self, person: Person) -> list[tuple[date, date | None, uuid.UUID | None]]:
        """Each shift they were given, in order. None for days off."""
        columns = (ShiftAssignment.starts_on, ShiftAssignment.ends_on, ShiftAssignment.shift_id)
        statement = select(*columns).where(ShiftAssignment.employee_id == person.employee_id)
        rows = await self.session.execute(statement.order_by(ShiftAssignment.starts_on))
        return [(row[0], row[1], row[2]) for row in rows]


async def planned(
    client: httpx.AsyncClient,
    caller: Caller,
    person: Person,
    first: date = SUNDAY,
    last: date | None = None,
) -> list[dict[str, Any]]:
    """What `/work-days` says of their days: one, unless it gets a last one."""
    params = {
        "employee_id": str(person.employee_id),
        "start_date": first.isoformat(),
        "end_date": (last or first).isoformat(),
    }
    response = await client.get(WORK_DAYS, headers=caller.headers, params=params)
    assert response.status_code == 200, response.text
    days: list[dict[str, Any]] = response.json()["days"]
    return days
