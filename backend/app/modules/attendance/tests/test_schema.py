"""Database rules of shifts, schedules, and who has them (DATABASE_SCHEMA §15)."""

import uuid
from datetime import time, timedelta
from typing import Any

import pytest
from sqlalchemy import func, select

from app.modules.attendance.models import (
    ScheduleAssignment,
    Shift,
    ShiftAssignment,
    WorkSchedule,
    WorkScheduleDay,
)
from app.modules.attendance.services.shifts import ShiftService
from app.modules.attendance.services.work_schedules import WorkScheduleService
from app.modules.attendance.tests.support import SUNDAY, Workforce, day
from tests.support.constraints import insert, schema_names, violated_constraint


def record(of: Workforce, model: Any, **values: Any) -> Any:
    return model(id=uuid.uuid7(), organization_id=of.organization_id, **values)


def shift(of: Workforce, **values: Any) -> Any:
    defaults = {"code": "X", "name_en": "X", "start_time": time(8), "end_time": time(16)}
    return record(of, Shift, **(defaults | values))


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"name_en": None}, "name_present"),
        ({"status": "lost"}, "status"),
        ({"break_minutes": -1}, "break_minutes_range"),
        ({"break_minutes": 721}, "break_minutes_range"),
    ],
)
async def test_shift_rules(workforce: Workforce, values: dict[str, Any], constraint: str) -> None:
    violated = await violated_constraint(workforce.session, shift(workforce, **values))
    assert violated == f"ck_shifts_{constraint}"


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"name_en": None}, "name_present"),
        ({"status": "lost"}, "status"),
        ({"cycle_days": 14}, "weekly_cycle"),
        ({"cycle_days": 0, "cycle_starts_on": SUNDAY}, "cycle_days_range"),
        ({"cycle_days": 113, "cycle_starts_on": SUNDAY}, "cycle_days_range"),
    ],
)
async def test_schedule_rules(
    workforce: Workforce, values: dict[str, Any], constraint: str
) -> None:
    schedule = record(workforce, WorkSchedule, **({"code": "X", "name_en": "X"} | values))
    violated = await violated_constraint(workforce.session, schedule)
    assert violated == f"ck_work_schedules_{constraint}"


@pytest.mark.parametrize(
    ("values", "constraint"),
    [({"day": 0}, "day_range"), ({"day": 113}, "day_range"), ({"work_mode": "moon"}, "work_mode")],
)
async def test_the_days_of_a_schedule(
    workforce: Workforce, values: dict[str, Any], constraint: str
) -> None:
    shift_id = await workforce.shift()
    schedule_id = await workforce.schedule({1: shift_id})
    keys = {"organization_id": workforce.organization_id, "work_schedule_id": schedule_id}
    worked = WorkScheduleDay(**keys, shift_id=shift_id, **({"day": 2} | values))
    violated = await violated_constraint(workforce.session, worked)
    assert violated == f"ck_work_schedule_days_{constraint}"


async def test_the_days_go_with_their_schedule(workforce: Workforce) -> None:
    schedule_id = await workforce.week()
    await workforce.session.delete(await workforce.session.get_one(WorkSchedule, schedule_id))
    await workforce.session.flush()
    of_it = WorkScheduleDay.work_schedule_id == schedule_id
    left = select(func.count()).select_from(WorkScheduleDay).where(of_it)
    assert (await workforce.session.execute(left)).scalar_one() == 0


async def test_two_schedules_never_share_a_day(workforce: Workforce) -> None:
    """Neither while one is for good, nor on a last day that is the other's first."""
    (person, colleague), week = await workforce.people(2), await workforce.week()
    await workforce.assigned(person, week, day(10), day(19))
    await workforce.assigned(person, week, day(30))

    def assignment(first: int, last: int | None, employee_id: uuid.UUID) -> Any:
        return record(
            workforce,
            ScheduleAssignment,
            employee_id=employee_id,
            work_schedule_id=week,
            starts_on=day(first),
            ends_on=day(last) if last is not None else None,
        )

    for first, last in ((19, 20), (0, 10), (12, 13), (0, None), (29, 30), (400, 401)):
        taken = assignment(first, last, person.employee_id)
        violated = await violated_constraint(workforce.session, taken)
        assert violated == "ex_schedule_assignments_no_overlap"
    for first, last, employee_id in (
        (0, 9, person.employee_id),
        (20, 29, person.employee_id),
        (0, None, colleague.employee_id),
    ):
        await insert(workforce.session, assignment(first, last, employee_id))


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"ends_on": day(-1)}, "days_in_order"),
        ({"cycle_offset": -1}, "cycle_offset_range"),
        ({"cycle_offset": 112}, "cycle_offset_range"),
    ],
)
async def test_schedule_assignment_rules(
    workforce: Workforce, values: dict[str, Any], constraint: str
) -> None:
    person, week = await workforce.person(), await workforce.week()
    terms = {"employee_id": person.employee_id, "work_schedule_id": week, "starts_on": day(0)}
    assignment = record(workforce, ScheduleAssignment, **terms, **values)
    violated = await violated_constraint(workforce.session, assignment)
    assert violated == f"ck_schedule_assignments_{constraint}"


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"ends_on": None}, "days_range"),
        ({"ends_on": day(31)}, "days_range"),
        ({"work_mode": None}, "work_mode_with_shift"),
        ({"shift_id": None}, "work_mode_with_shift"),
        ({"work_mode": "moon"}, "work_mode"),
        ({"work_mode": "remote", "business_location_id": ...}, "location_where_worked"),
        (
            {"shift_id": None, "work_mode": None, "business_location_id": ...},
            "location_where_worked",
        ),
    ],
)
async def test_shift_assignment_rules(
    workforce: Workforce, values: dict[str, Any], constraint: str
) -> None:
    person = await workforce.person()
    if "business_location_id" in values:
        values = values | {"business_location_id": workforce.records.business_location_id}
    terms = {
        "employee_id": person.employee_id,
        "shift_id": await workforce.shift(),
        "work_mode": "office",
        "starts_on": day(0),
        "ends_on": day(0),
    }
    violated = await violated_constraint(
        workforce.session, record(workforce, ShiftAssignment, **(terms | values))
    )
    assert violated == f"ck_shift_assignments_{constraint}"


async def test_two_given_shifts_never_share_a_day(workforce: Workforce) -> None:
    person, shift_id = await workforce.person(), await workforce.shift()
    await workforce.given(person, shift_id, day(0), day(3))
    off = record(
        workforce,
        ShiftAssignment,
        employee_id=person.employee_id,
        starts_on=day(3),
        ends_on=day(3) + timedelta(days=1),
    )
    violated = await violated_constraint(workforce.session, off)
    assert violated == "ex_shift_assignments_no_overlap"


async def test_everything_belongs_to_one_organization(
    workforce: Workforce, elsewhere: Workforce
) -> None:
    person, shift_id = await workforce.person(), await workforce.shift()
    week, their_week = await workforce.week(), await elsewhere.week()
    their_shift, their_person = await elsewhere.shift(), await elsewhere.person()
    their_location = elsewhere.records.business_location_id
    keys = {"organization_id": workforce.organization_id}
    own = {"employee_id": person.employee_id, "starts_on": day(0)}
    scheduled = own | {"work_schedule_id": week}
    given = own | {"ends_on": day(0), "shift_id": shift_id, "work_mode": "office"}
    records = [
        WorkScheduleDay(**keys, work_schedule_id=their_week, day=6, shift_id=shift_id),
        WorkScheduleDay(**keys, work_schedule_id=week, day=6, shift_id=their_shift),
        *(
            record(workforce, ScheduleAssignment, **(scheduled | foreign))
            for foreign in (
                {"employee_id": their_person.employee_id},
                {"work_schedule_id": their_week},
                {"business_location_id": their_location},
            )
        ),
        *(
            record(workforce, ShiftAssignment, **(given | foreign))
            for foreign in (
                {"employee_id": their_person.employee_id},
                {"shift_id": their_shift},
                {"business_location_id": their_location},
            )
        ),
    ]
    for foreign in records:
        assert (await violated_constraint(workforce.session, foreign)).startswith("fk_")


def test_every_mapped_constraint_exists() -> None:
    """A renamed constraint would otherwise surface as a 500 instead of a field error."""
    assert set(ShiftService.constraints) | set(WorkScheduleService.constraints) <= schema_names()
