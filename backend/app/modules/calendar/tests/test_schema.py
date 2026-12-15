"""Database rules of work calendars, holidays, and events (DATABASE_SCHEMA §12)."""

import uuid
from datetime import date, time, timedelta
from typing import Any

import pytest

from app.modules.calendar.models import (
    CalendarEvent,
    EventAttendee,
    PublicHoliday,
    WorkCalendar,
    WorkCalendarBranch,
    WorkCalendarDay,
)
from app.modules.calendar.tests.support import Agenda, ahead
from tests.support.constraints import violated_constraint

DAY = date(2027, 3, 10)


@pytest.mark.parametrize(
    ("overrides", "constraint"),
    [
        ({"event_type": "party"}, "ck_calendar_events_event_type"),
        ({"visibility": "secret"}, "ck_calendar_events_visibility"),
        ({"status": "lost"}, "ck_calendar_events_status"),
        ({"ends_at": ahead(6)}, "ck_calendar_events_times_in_order"),
        ({"starts_on": DAY}, "ck_calendar_events_dates_together"),
        (
            {"starts_on": DAY, "ends_on": DAY - timedelta(days=1)},
            "ck_calendar_events_dates_in_order",
        ),
        ({"visibility": "department"}, "ck_calendar_events_department_audience"),
        ({"remind_minutes_before": -1}, "ck_calendar_events_remind_minutes_before_range"),
        ({"remind_minutes_before": 20_161}, "ck_calendar_events_remind_minutes_before_range"),
        ({"description": "x" * 2001}, "ck_calendar_events_description_length"),
    ],
)
async def test_event_rules(agenda: Agenda, overrides: dict[str, Any], constraint: str) -> None:
    organizer = await agenda.person()
    assert await violated_constraint(agenda.session, event(agenda, organizer, **overrides)) == (
        constraint
    )


def event(agenda: Agenda, organizer: Any, **overrides: Any) -> CalendarEvent:
    values: dict[str, Any] = {
        "title": "Synthetic event",
        "event_type": "meeting",
        "visibility": "invitees",
        "starts_at": ahead(),
        "ends_at": ahead() + timedelta(hours=1),
    }
    return CalendarEvent(
        id=uuid.uuid7(),
        organization_id=agenda.organization_id,
        organizer_user_id=organizer.user_id,
        **(values | overrides),
    )


async def test_an_event_names_a_department_only_if_it_is_for_one(agenda: Agenda) -> None:
    record = event(agenda, await agenda.person(), department_id=agenda.records.department_id)
    assert await violated_constraint(agenda.session, record) == (
        "ck_calendar_events_department_audience"
    )


async def test_everything_belongs_to_one_organization(agenda: Agenda, elsewhere: Agenda) -> None:
    organizer = await agenda.person()
    theirs = await elsewhere.work_calendar()
    foreign = elsewhere.records
    keys = {"organization_id": agenda.organization_id}
    records = [
        event(agenda, organizer, visibility="department", department_id=foreign.department_id),
        EventAttendee(
            calendar_event_id=await elsewhere.event(await elsewhere.person()),
            user_id=organizer.user_id,
            **keys,
        ),
        WorkCalendarDay(
            work_calendar_id=theirs, weekday=5, start_time=time(9), end_time=time(10), **keys
        ),
        WorkCalendarBranch(work_calendar_id=theirs, branch_id=agenda.records.branch_id, **keys),
        WorkCalendarBranch(
            work_calendar_id=await agenda.work_calendar(), branch_id=foreign.branch_id, **keys
        ),
        PublicHoliday(
            id=uuid.uuid7(),
            work_calendar_id=theirs,
            name_en="Synthetic",
            starts_on=DAY,
            ends_on=DAY,
            **keys,
        ),
    ]
    for record in records:
        violated = await violated_constraint(agenda.session, record)
        assert violated.startswith(f"fk_{record.__tablename__}_organization_id"), violated


async def test_one_default_and_one_calendar_per_branch(agenda: Agenda) -> None:
    default = await agenda.work_calendar(is_default=True)
    branch_id = agenda.records.branch_id
    await agenda.work_calendar(branches=[branch_id])
    keys = {"organization_id": agenda.organization_id}
    second = WorkCalendar(id=uuid.uuid7(), name_en="Synthetic", is_default=True, **keys)
    assert await violated_constraint(agenda.session, second) == "uq_work_calendars_default"
    twice = WorkCalendarBranch(work_calendar_id=default, branch_id=branch_id, **keys)
    assert await violated_constraint(agenda.session, twice) == "pk_work_calendar_branches"
    nameless = WorkCalendar(id=uuid.uuid7(), **keys)
    assert await violated_constraint(agenda.session, nameless) == "ck_work_calendars_name_present"


async def test_the_days_of_a_week(agenda: Agenda) -> None:
    calendar_id = await agenda.work_calendar()
    keys = {"organization_id": agenda.organization_id, "work_calendar_id": calendar_id}
    for weekday, start, end, constraint in (
        (0, 9, 17, "ck_work_calendar_days_weekday_range"),
        (8, 9, 17, "ck_work_calendar_days_weekday_range"),
        (5, 9, 9, "ck_work_calendar_days_hours_in_order"),
    ):
        day = WorkCalendarDay(weekday=weekday, start_time=time(start), end_time=time(end), **keys)
        assert await violated_constraint(agenda.session, day) == constraint


@pytest.mark.parametrize(
    ("overrides", "constraint"),
    [
        ({"name_en": None}, "ck_public_holidays_name_present"),
        ({"ends_on": DAY - timedelta(days=1)}, "ck_public_holidays_days_range"),
        ({"ends_on": DAY + timedelta(days=31)}, "ck_public_holidays_days_range"),
        (
            {"ends_on": DAY + timedelta(days=1), "is_half_day": True},
            "ck_public_holidays_half_day_single",
        ),
        ({"starts_on": DAY, "ends_on": DAY}, "uq_public_holidays_work_calendar_id_starts_on"),
    ],
)
async def test_holiday_rules(agenda: Agenda, overrides: dict[str, Any], constraint: str) -> None:
    calendar_id = await agenda.work_calendar()
    if constraint.startswith("uq_"):
        await agenda.holiday(calendar_id, DAY)
    values = {"name_en": "Synthetic holiday", "starts_on": DAY, "ends_on": DAY} | overrides
    record = PublicHoliday(
        id=uuid.uuid7(),
        organization_id=agenda.organization_id,
        work_calendar_id=calendar_id,
        **values,
    )
    assert await violated_constraint(agenda.session, record) == constraint
