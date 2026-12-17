"""Database rules of timesheets (DATABASE_SCHEMA §15, D-109)."""

import uuid
from typing import Any

import pytest
from sqlalchemy import func, select

from app.modules.approvals.tests.support import Person
from app.modules.attendance.tests.support import day
from app.modules.calendar.tests.support import Agenda
from app.modules.timesheets.models import (
    ActivityCode,
    Timesheet,
    TimesheetEntry,
    TimesheetSettings,
)
from app.modules.timesheets.services.activities import ActivityCodeService
from tests.support.constraints import insert, schema_names, violated_constraint


def record(of: Agenda, model: Any, **values: Any) -> Any:
    return model(id=uuid.uuid7(), organization_id=of.organization_id, **values)


def sheet(of: Agenda, person: Person, **values: Any) -> Any:
    terms = {"week_starts_on": day(0), "status": "draft"} | values
    return record(of, Timesheet, employee_id=person.employee_id, **terms)


def activity(of: Agenda, **values: Any) -> Any:
    return record(of, ActivityCode, **({"code": "SITE", "name_en": "Synthetic"} | values))


def entry(of: Agenda, sheet_id: uuid.UUID, activity_id: uuid.UUID, **values: Any) -> Any:
    terms = {"position": 1, "work_date": day(0), "minutes": 60} | values
    keys = {"timesheet_id": sheet_id, "activity_code_id": activity_id}
    return TimesheetEntry(organization_id=of.organization_id, **keys, **terms)


@pytest.mark.parametrize(
    ("values", "constraint"),
    [({"name_en": None}, "name_present"), ({"status": "lost"}, "status")],
)
async def test_activity_rules(agenda: Agenda, values: dict[str, Any], constraint: str) -> None:
    violated = await violated_constraint(agenda.session, activity(agenda, **values))
    assert violated == f"ck_activity_codes_{constraint}"


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"status": "cancelled", "number": "TSH-1"}, "status"),
        ({"status": "in_review"}, "number_once_sent"),
    ],
)
async def test_sheet_rules(
    agenda: Agenda, person: Person, values: dict[str, Any], constraint: str
) -> None:
    violated = await violated_constraint(agenda.session, sheet(agenda, person, **values))
    assert violated == f"ck_timesheets_{constraint}"


async def test_a_week_has_one_sheet(agenda: Agenda, person: Person) -> None:
    await insert(agenda.session, sheet(agenda, person))
    again = sheet(agenda, person, number="TSH-1", status="approved")
    violated = await violated_constraint(agenda.session, again)
    assert violated == "uq_timesheets_organization_id_employee_id_week_starts_on"
    await insert(agenda.session, sheet(agenda, person, week_starts_on=day(7), number="TSH-1"))
    taken = sheet(agenda, await agenda.person(), number="TSH-1")
    violated = await violated_constraint(agenda.session, taken)
    assert violated == "uq_timesheets_organization_id_number"


@pytest.mark.parametrize("minutes", [0, 1441])
async def test_an_entry_is_of_one_day(agenda: Agenda, person: Person, minutes: int) -> None:
    week, site = sheet(agenda, person), activity(agenda)
    await insert(agenda.session, week)
    await insert(agenda.session, site)
    violated = await violated_constraint(
        agenda.session, entry(agenda, week.id, site.id, minutes=minutes)
    )
    assert violated == "ck_timesheet_entries_minutes_range"


async def test_one_row_of_settings(agenda: Agenda) -> None:
    violated = await violated_constraint(
        agenda.session, record(agenda, TimesheetSettings, week_start=8)
    )
    assert violated == "ck_timesheet_settings_week_start_range"
    row = record(agenda, TimesheetSettings)
    await insert(agenda.session, row)
    await agenda.session.refresh(row)
    assert row.week_start == 7
    violated = await violated_constraint(agenda.session, record(agenda, TimesheetSettings))
    assert violated == "uq_timesheet_settings_organization_id"


async def test_everything_belongs_to_one_organization(
    agenda: Agenda, person: Person, elsewhere: Agenda
) -> None:
    session = agenda.session
    week, site, theirs = sheet(agenda, person), activity(agenda), activity(elsewhere)
    their_week = sheet(elsewhere, await elsewhere.person())
    for each in (week, site, theirs, their_week):
        await insert(session, each)
    center = await elsewhere.staff.factories.cost_centers.create(
        session, organization_id=elsewhere.organization_id
    )
    center_id = center.id
    await session.commit()
    their_person = await elsewhere.person()
    for foreign in (
        sheet(agenda, their_person),
        entry(agenda, their_week.id, site.id),
        entry(agenda, week.id, theirs.id),
        entry(agenda, week.id, site.id, cost_center_id=center_id),
    ):
        assert (await violated_constraint(session, foreign)).startswith("fk_")


async def test_the_entries_go_with_their_sheet(agenda: Agenda, person: Person) -> None:
    week, site = sheet(agenda, person), activity(agenda)
    for each in (week, site):
        await insert(agenda.session, each)
    await insert(agenda.session, entry(agenda, week.id, site.id))
    sheet_id = week.id
    await agenda.session.delete(week)
    await agenda.session.flush()
    left = select(func.count()).where(TimesheetEntry.timesheet_id == sheet_id)
    assert (await agenda.session.execute(left)).scalar_one() == 0


def test_every_mapped_constraint_exists() -> None:
    """A renamed constraint would otherwise surface as a 500 instead of a field error."""
    assert set(ActivityCodeService.constraints) <= schema_names()
