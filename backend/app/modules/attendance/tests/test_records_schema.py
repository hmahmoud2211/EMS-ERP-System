"""Database rules of recorded days, corrections, overtime, and settings (DATABASE_SCHEMA §15)."""

import uuid
from datetime import datetime
from typing import Any

import pytest

from app.modules.approvals.tests.support import Person
from app.modules.attendance.models import (
    AttendanceCorrection,
    AttendanceRecord,
    AttendanceSettings,
    CorrectionStay,
    OvertimeRequest,
    Stay,
    TimeOff,
)
from app.modules.attendance.tests.support import Workforce, at, day
from tests.support.constraints import insert, violated_constraint


def of(workforce: Workforce, model: Any, **values: Any) -> Any:
    return model(id=uuid.uuid7(), organization_id=workforce.organization_id, **values)


def record(workforce: Workforce, person: Person, number: int = 0, **values: Any) -> Any:
    defaults: dict[str, Any] = {
        "employee_id": person.employee_id,
        "work_date": day(number),
        "timezone": "Africa/Cairo",
        "status": "open",
        "closes_at": at(f"{number} 23:00"),
    }
    return of(workforce, AttendanceRecord, **(defaults | values))


def stay(workforce: Workforce, record: Any, start: str, end: str | None, **values: Any) -> Any:
    left: dict[str, Any] = {}
    if end is not None:
        received: datetime = at(end)
        left = {
            "check_out_at": received,
            "check_out_received_at": received,
            "check_out_method": "mobile",
        }
    defaults: dict[str, Any] = {
        "attendance_record_id": record.id,
        "employee_id": record.employee_id,
        "check_in_at": at(start),
        "check_in_received_at": at(start),
        "check_in_method": "mobile",
        "work_mode": "office",
    }
    return of(workforce, Stay, **(defaults | left | values))


def correction(workforce: Workforce, person: Person, **values: Any) -> Any:
    defaults = {
        "employee_id": person.employee_id,
        "work_date": day(0),
        "reason": "Synthetic",
        "status": "in_review",
        "origin": "request",
        "number": f"COR-{uuid.uuid4()}",
    }
    return of(workforce, AttendanceCorrection, **(defaults | values))


def time_off(workforce: Workforce, person: Person, **values: Any) -> Any:
    defaults = {
        "employee_id": person.employee_id,
        "work_date": day(0),
        "part": "full",
        "source_type": "synthetic.record",
        "source_id": uuid.uuid7(),
    }
    return of(workforce, TimeOff, **(defaults | values))


def overtime(workforce: Workforce, person: Person, **values: Any) -> Any:
    defaults = {
        "employee_id": person.employee_id,
        "work_date": day(0),
        "reason": "Synthetic",
        "status": "in_review",
        "number": f"OVT-{uuid.uuid4()}",
        "minutes": 60,
    }
    return of(workforce, OvertimeRequest, **(defaults | values))


@pytest.fixture
async def person(workforce: Workforce) -> Person:
    return await workforce.person()


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"status": "lost"}, "status"),
        ({"day_kind": "moon"}, "day_kind"),
        ({"plan_source": "moon"}, "plan_source"),
        ({"planned_work_mode": "moon"}, "planned_work_mode"),
        ({"planned_starts_at": at("0 08:00")}, "planned_hours"),
        ({"planned_ends_at": at("0 08:00")}, "planned_hours"),
        (
            {"planned_starts_at": at("0 08:00"), "planned_ends_at": at("0 08:00")},
            "planned_hours",
        ),
        *(
            ({name: -1}, "counts_not_negative")
            for name in (
                *("planned_minutes", "planned_break_minutes", "worked_minutes"),
                *("late_minutes", "early_leave_minutes", "extra_minutes"),
            )
        ),
    ],
)
async def test_record_rules(
    workforce: Workforce, person: Person, values: dict[str, Any], constraint: str
) -> None:
    violated = await violated_constraint(workforce.session, record(workforce, person, **values))
    assert violated == f"ck_attendance_records_{constraint}"


async def test_one_record_a_day(workforce: Workforce, person: Person) -> None:
    await insert(workforce.session, record(workforce, person))
    again = await violated_constraint(workforce.session, record(workforce, person))
    assert again == "uq_attendance_records_organization_id_employee_id_work_date"
    await insert(workforce.session, record(workforce, person, 1))


@pytest.mark.parametrize(
    ("end", "values", "constraint"),
    [
        ("0 08:00", {}, "in_order"),
        ("0 16:00", {"check_out_method": None}, "check_out_whole"),
        ("0 16:00", {"check_out_received_at": None}, "check_out_whole"),
        (None, {"check_out_method": "mobile"}, "check_out_whole"),
        (None, {"check_out_received_at": at("0 16:00")}, "check_out_whole"),
        ("0 16:00", {"check_in_method": "guess"}, "check_in_method"),
        ("0 16:00", {"check_out_method": "guess"}, "check_out_method"),
        ("0 16:00", {"work_mode": "moon"}, "work_mode"),
        ("0 16:00", {"check_in_place": "moon"}, "check_in_place"),
        ("0 16:00", {"check_out_place": "moon"}, "check_out_place"),
        ("0 16:00", {"check_in_distance_meters": -1}, "distances"),
        (
            "0 16:00",
            {"check_in_distance_meters": 5, "check_out_distance_meters": -1},
            "distances",
        ),
    ],
)
async def test_stay_rules(
    workforce: Workforce, person: Person, end: str | None, values: dict[str, Any], constraint: str
) -> None:
    of_day = record(workforce, person)
    await insert(workforce.session, of_day)
    bad = stay(workforce, of_day, "0 08:00", end, **values)
    violated = await violated_constraint(workforce.session, bad)
    assert violated == f"ck_attendance_stays_{constraint}"


async def test_nobody_is_in_two_places_at_once(workforce: Workforce, person: Person) -> None:
    """Not on two days either. What a correction replaced doesn't count."""
    colleague = await workforce.person()
    today, tomorrow = record(workforce, person), record(workforce, person, 1)
    theirs = record(workforce, colleague)
    replaced_by = correction(workforce, person)
    for each in (today, tomorrow, theirs, replaced_by):
        await insert(workforce.session, each)
    await insert(workforce.session, stay(workforce, today, "0 08:00", "0 12:00"))
    for of_day in (today, tomorrow):
        meets = stay(workforce, of_day, "0 11:59", "0 13:00")
        violated = await violated_constraint(workforce.session, meets)
        assert violated == "ex_attendance_stays_no_overlap"
    for fine in (
        stay(workforce, today, "0 12:00", "0 13:00"),
        stay(workforce, theirs, "0 08:00", "0 12:00"),
        stay(workforce, today, "0 09:00", "0 10:00", replaced_by_id=replaced_by.id),
        stay(workforce, today, "0 14:00", None),
    ):
        await insert(workforce.session, fine)
    again = stay(workforce, today, "0 15:00", None)
    assert await violated_constraint(workforce.session, again) == "uq_attendance_stays_open"


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"status": "lost"}, "status"),
        ({"origin": "moon"}, "origin"),
        # A request has a number, and what HR enters has none.
        ({"number": None}, "number_of_a_request"),
        ({"origin": "entry", "status": "approved"}, "number_of_a_request"),
    ],
)
async def test_correction_rules(
    workforce: Workforce, person: Person, values: dict[str, Any], constraint: str
) -> None:
    violated = await violated_constraint(workforce.session, correction(workforce, person, **values))
    assert violated == f"ck_attendance_corrections_{constraint}"


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"status": "lost"}, "status"),
        ({"minutes": 0}, "minutes_range"),
        ({"minutes": 1441}, "minutes_range"),
    ],
)
async def test_overtime_rules(
    workforce: Workforce, person: Person, values: dict[str, Any], constraint: str
) -> None:
    violated = await violated_constraint(workforce.session, overtime(workforce, person, **values))
    assert violated == f"ck_overtime_requests_{constraint}"


@pytest.mark.parametrize("make", [correction, overtime])
async def test_one_open_request_a_day(workforce: Workforce, person: Person, make: Any) -> None:
    table = make(workforce, person).__tablename__
    await insert(workforce.session, make(workforce, person, number="SYN-1", status="returned"))
    again = await violated_constraint(workforce.session, make(workforce, person))
    assert again == f"uq_{table}_open"
    taken = make(workforce, person, number="SYN-1", status="rejected")
    violated = await violated_constraint(workforce.session, taken)
    assert violated == f"uq_{table}_organization_id_number"
    for fine in (
        make(workforce, person, status="rejected"),
        make(workforce, person, work_date=day(1)),
    ):
        await insert(workforce.session, fine)


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"late_grace_minutes": -1}, "late_grace_minutes_range"),
        ({"late_grace_minutes": 241}, "late_grace_minutes_range"),
        ({"early_leave_grace_minutes": 241}, "early_leave_grace_minutes_range"),
        ({"correction_days": 0}, "correction_days_range"),
        ({"correction_days": 367}, "correction_days_range"),
        ({"offline_hours": 0}, "offline_hours_range"),
        ({"offline_hours": 337}, "offline_hours_range"),
    ],
)
async def test_settings_rules(
    workforce: Workforce, values: dict[str, Any], constraint: str
) -> None:
    violated = await violated_constraint(
        workforce.session, of(workforce, AttendanceSettings, **values)
    )
    assert violated == f"ck_attendance_settings_{constraint}"


async def test_one_row_of_settings(workforce: Workforce) -> None:
    await insert(workforce.session, of(workforce, AttendanceSettings))
    again = await violated_constraint(workforce.session, of(workforce, AttendanceSettings))
    assert again == "uq_attendance_settings_organization_id"


async def test_nobody_is_excused_twice_from_the_same_part_of_a_day(
    workforce: Workforce, person: Person
) -> None:
    await insert(workforce.session, time_off(workforce, person, part="morning"))
    again = await violated_constraint(
        workforce.session, time_off(workforce, person, part="morning")
    )
    assert again.startswith("uq_attendance_time_off_organization_id_employee_id_work_")
    for other in ({"part": "afternoon"}, {"part": "morning", "work_date": day(1)}):
        await insert(workforce.session, time_off(workforce, person, **other))
    for wrong, name in (
        (time_off(workforce, person, part="evening", work_date=day(2)), "time_off_part"),
        (record(workforce, person, 1, time_off="evening"), "records_time_off"),
    ):
        assert await violated_constraint(workforce.session, wrong) == f"ck_attendance_{name}"


async def test_the_stays_asked_for(workforce: Workforce, person: Person) -> None:
    asked = correction(workforce, person)
    await insert(workforce.session, asked)

    def wanted(**values: Any) -> CorrectionStay:
        defaults: dict[str, Any] = {
            "position": 1,
            "check_in_at": at("0 08:00"),
            "check_out_at": at("0 16:00"),
            "work_mode": "office",
        }
        keys = {"organization_id": workforce.organization_id, "correction_id": asked.id}
        return CorrectionStay(**keys, **(defaults | values))

    for values, constraint in (
        ({"check_out_at": at("0 08:00")}, "in_order"),
        ({"work_mode": "moon"}, "work_mode"),
    ):
        violated = await violated_constraint(workforce.session, wanted(**values))
        assert violated == f"ck_attendance_correction_stays_{constraint}"


async def test_everything_belongs_to_one_organization(
    workforce: Workforce, elsewhere: Workforce, person: Person
) -> None:
    stranger = await elsewhere.person()
    theirs, their_correction = record(elsewhere, stranger), correction(elsewhere, stranger)
    for each in (theirs, their_correction):
        await insert(elsewhere.session, each)
    own = record(workforce, person)
    await insert(workforce.session, own)
    their_location = elsewhere.records.business_location_id
    times = {"check_in_at": at("0 08:00"), "check_out_at": at("0 16:00"), "work_mode": "office"}
    for foreign in (
        record(workforce, stranger, 1),
        record(workforce, person, 1, shift_id=await elsewhere.shift()),
        record(workforce, person, 1, planned_location_id=their_location),
        stay(workforce, own, "0 08:00", "0 09:00", attendance_record_id=theirs.id),
        stay(workforce, own, "0 08:00", "0 09:00", employee_id=stranger.employee_id),
        stay(workforce, own, "0 08:00", "0 09:00", business_location_id=their_location),
        stay(workforce, own, "0 08:00", "0 09:00", correction_id=their_correction.id),
        stay(workforce, own, "0 08:00", "0 09:00", replaced_by_id=their_correction.id),
        correction(workforce, stranger, work_date=day(1)),
        overtime(workforce, stranger),
        time_off(workforce, stranger),
        CorrectionStay(
            organization_id=workforce.organization_id,
            correction_id=their_correction.id,
            position=1,
            **times,
        ),
    ):
        assert (await violated_constraint(workforce.session, foreign)).startswith("fk_")
