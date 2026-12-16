"""Days that another module excuses an employee from (D-107): what it does to their plan, to days
already recorded, and to the report. The shift is 08:00 to 16:00 in Cairo, Sunday to Thursday."""

import uuid
from collections.abc import Mapping
from decimal import Decimal
from typing import Final

import pytest
from sqlalchemy import select

from app.core.config import Settings
from app.modules.approvals.tests.support import Person
from app.modules.attendance.interface import DayPart, TimeOffSource, excuse, planned_days
from app.modules.attendance.models import TimeOff
from app.modules.attendance.permissions import VIEW
from app.modules.attendance.services.closing import close_days
from app.modules.attendance.tests.support import Workforce, at, day
from app.modules.attendance.tests.timeclock import REPORT, Timeclock
from app.modules.employees.interface import employees_in
from app.shared.registries import get_registry
from app.shared.schemas.period import Period
from app.shared.services.jobs import JobContext
from app.shared.services.scope import DataScope, OrgScope
from tests.support.http import app_of
from tests.support.jobs import job_sessions

FULL, MORNING, AFTERNOON = DayPart
FIRST: Final = uuid.UUID(int=1)
SECOND: Final = uuid.UUID(int=2)


@pytest.fixture
async def person(workforce: Workforce) -> Person:
    person = await workforce.person()
    await workforce.assigned(person, await workforce.week(), day(0))
    return person


async def excused(
    workforce: Workforce, person: Person, days: Mapping[int, DayPart], record: uuid.UUID = FIRST
) -> None:
    source = TimeOffSource(workforce.organization_id, person.employee_id, "synthetic.leave", record)
    parts = {day(number): part for number, part in days.items()}
    await excuse(workforce.session, source, parts, at("6 12:00"))
    await workforce.session.commit()


async def kept(workforce: Workforce, person: Person) -> dict[int, str]:
    statement = select(TimeOff.work_date, TimeOff.part).where(
        TimeOff.employee_id == person.employee_id
    )
    rows = await workforce.session.execute(statement.order_by(TimeOff.work_date, TimeOff.part))
    return {(on - day(0)).days: part for on, part in rows}


async def test_a_day_off_is_taken_out_of_the_plan(
    timeclock: Timeclock, workforce: Workforce, person: Person
) -> None:
    await excused(workforce, person, {0: FULL, 1: MORNING})
    whole, half, none = await timeclock.days(person, 0, 2)
    assert (whole["kind"], whole["time_off"], whole["work"]) == ("working", "full", None)
    assert (half["time_off"], half["work"]["start_time"]) == ("morning", "08:00")
    assert (none["time_off"], none["work"]["start_time"]) == (None, "08:00")


async def test_two_halves_make_a_whole_day(
    timeclock: Timeclock, workforce: Workforce, person: Person
) -> None:
    await excused(workforce, person, {0: MORNING})
    await excused(workforce, person, {0: AFTERNOON}, SECOND)
    [whole] = await timeclock.days(person)
    assert (whole["time_off"], whole["work"]) == ("full", None)


async def test_what_they_would_have_worked(workforce: Workforce, person: Person) -> None:
    """Leave is counted from it, whatever leave they already have."""
    await excused(workforce, person, {0: FULL})
    scope = OrgScope(workforce.organization_id, DataScope.ORGANIZATION)
    employed = await employees_in(workforce.session, scope, [person.employee_id])
    planned = await planned_days(
        workforce.session, workforce.organization_id, employed, Period(day(0), day(0))
    )
    [whole] = planned[person.employee_id]
    assert whole.time_off is None
    assert whole.work is not None


async def test_saying_so_again_replaces_it(workforce: Workforce, person: Person) -> None:
    await excused(workforce, person, {0: FULL, 1: FULL})
    await excused(workforce, person, {3: FULL}, SECOND)
    await excused(workforce, person, {1: MORNING, 2: FULL})
    assert await kept(workforce, person) == {1: "morning", 2: "full", 3: "full"}
    await excused(workforce, person, {})
    assert await kept(workforce, person) == {3: "full"}


async def test_recorded_days_are_counted_again(
    timeclock: Timeclock, workforce: Workforce, person: Person, settings: Settings
) -> None:
    await timeclock.settings(absences_from=day(0))
    await timeclock.checked(person, "1 10:00", "1 16:00")
    registry = get_registry(app_of(timeclock.client))
    context = JobContext(job_sessions(workforce.session), registry, settings)
    await close_days(context, at("3 12:00"))
    assert (await timeclock.came_to(person, 0))[0] == "absent"
    assert await timeclock.came_to(person, 1) == ("present", 360, 120, 0, 0)

    await excused(workforce, person, {0: FULL, 1: MORNING})
    assert (await timeclock.came_to(person, 0))[0] == "on_leave"
    # Half of the eight hours were to be worked, and nobody is late for them.
    assert await timeclock.came_to(person, 1) == ("present", 360, 0, 0, 120)
    record = await timeclock.record(person, 1)
    assert (record.time_off, record.planned_minutes) == ("morning", 240)

    await excused(workforce, person, {})
    assert (await timeclock.came_to(person, 0))[0] == "absent"
    assert await timeclock.came_to(person, 1) == ("present", 360, 120, 0, 0)


async def test_nobody_on_leave_is_absent(
    timeclock: Timeclock, workforce: Workforce, person: Person, settings: Settings
) -> None:
    await timeclock.settings(absences_from=day(0))
    await excused(workforce, person, {0: FULL, 1: AFTERNOON})
    context = JobContext(
        job_sessions(workforce.session), get_registry(app_of(timeclock.client)), settings
    )
    await close_days(context, at("2 12:00"))
    on_leave, half = await timeclock.days(person, 0, 1)
    assert on_leave["attendance"] is None
    # They were to work the other half.
    assert half["attendance"]["status"] == "absent"


async def test_the_report_counts_leave_by_halves(
    timeclock: Timeclock, workforce: Workforce, person: Person
) -> None:
    await timeclock.checked(person, "1 12:00", "1 16:00")
    await excused(workforce, person, {0: FULL, 1: MORNING, 2: AFTERNOON})
    timeclock.now = at("6 12:00")
    viewer = workforce.caller(await workforce.person(), VIEW)
    params = {"start_date": str(day(0)), "end_date": str(day(4))}
    answer = await timeclock.client.get(REPORT, headers=viewer.headers, params=params)
    [mine] = [
        item for item in answer.json()["items"] if item["employee"]["id"] == str(person.employee_id)
    ]
    assert Decimal(mine["leave_days"]) == 2
    assert (mine["planned_days"], mine["planned_minutes"]) == (4, 240 + 240 + 480 + 480)
    assert (mine["attended_days"], mine["unrecorded_days"]) == (1, 3)


async def test_it_stays_within_the_organization(
    timeclock: Timeclock, workforce: Workforce, elsewhere: Workforce, person: Person
) -> None:
    stranger = await elsewhere.person()
    await elsewhere.assigned(stranger, await elsewhere.week(), day(0))
    await excused(elsewhere, stranger, {0: FULL})
    [mine] = await timeclock.days(person)
    assert mine["time_off"] is None
    # The same record's id in another organization is another record.
    await excused(workforce, person, {})
    assert await kept(elsewhere, stranger) == {0: "full"}
