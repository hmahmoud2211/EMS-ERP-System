"""Filling in a week of one's own (D-109), with no permission at all. It is a Thursday in March,
17:00, in a week that began on Sunday."""

import uuid
from datetime import date
from typing import Any

import pytest

from app.modules.approvals.tests.support import Person
from app.modules.attendance.tests.support import at, day
from app.modules.employees.interface import EmployeeSummary, Employment
from app.modules.employees.tests.api import set_status
from app.modules.employees.tests.factories import set_joined_on
from app.modules.organizations.interface import CostCenter, RecordStatus
from app.modules.timesheets.schemas.sheets import MAX_ENTRIES
from app.modules.timesheets.services.entries import DaysWorked
from app.modules.timesheets.tests.support import ACTIVITIES, OWN_SHEETS, WEEKS, Office, worked
from app.modules.timesheets.weeks import Week
from tests.support.access import Caller
from tests.support.api import error_code, field_errors
from tests.support.audit import audited_actions


def entries(sheet: dict[str, Any]) -> list[tuple[str, str, int, str | None]]:
    """Each entry's day, activity, minutes, and note."""
    return [
        (each["work_date"], each["activity_code"]["id"], each["minutes"], each["note"])
        for each in sheet["entries"]
    ]


def employed(joined_on: date, left_on: date | None) -> Employment:
    summary = EmployeeSummary(
        id=uuid.uuid7(), employee_code="SYN-1", full_name_en="Synthetic", full_name_ar=None
    )
    return Employment(summary, uuid.uuid7(), is_active=True, joined_on=joined_on, left_on=left_on)


async def test_a_week_has_no_sheet_until_something_is_entered(
    office: Office, person: Person, activity: uuid.UUID
) -> None:
    nothing = {
        "starts_on": str(day(0)),
        "ends_on": str(day(6)),
        "version": None,
        "can_change": True,
        "timesheet": None,
    }
    for number in (0, 4, 6):
        assert await office.week(person, number) == nothing
    emptied = await office.save(person)
    assert (emptied.status_code, emptied.json()) == (200, nothing)
    assert (await office.get(OWN_SHEETS, person))["items"] == []


async def test_a_week_is_saved_in_the_order_of_its_days(
    office: Office, person: Person, activity: uuid.UUID
) -> None:
    """And within a day, as it was entered."""
    other, center = await office.activity(), await office.cost_center()
    sheet = await office.saved(
        person,
        worked(activity, 3, 240, note="  Synthetic note "),
        worked(other, 0, 60),
        worked(activity, 3, 30, cost_center_id=str(center)),
        worked(activity, 0, 450),
        number=2,
    )
    assert entries(sheet) == [
        (str(day(0)), str(other), 60, None),
        (str(day(0)), str(activity), 450, None),
        (str(day(3)), str(activity), 240, "Synthetic note"),
        (str(day(3)), str(activity), 30, None),
    ]
    assert [each["cost_center"] and each["cost_center"]["id"] for each in sheet["entries"]] == [
        *(None, None, None),
        str(center),
    ]
    assert (sheet["status"], sheet["number"], sheet["minutes"]) == ("draft", None, 780)
    assert (sheet["week_starts_on"], sheet["week_ends_on"]) == (str(day(0)), str(day(6)))
    assert (sheet["approval"], sheet["reopen_reason"], sheet["decided_at"]) == (None, None, None)
    assert sheet["employee"]["id"] == str(person.employee_id)
    week = await office.week(person, 6)
    assert (week["version"], week["timesheet"]) == (sheet["version"], sheet)
    [listed] = (await office.get(OWN_SHEETS, person))["items"]
    assert (listed["id"], listed["minutes"], listed["status"]) == (sheet["id"], 780, "draft")


async def test_saving_replaces_what_the_week_had(
    office: Office, person: Person, activity: uuid.UUID
) -> None:
    first = await office.saved(
        person, worked(activity, 0), worked(activity, 1), worked(activity, 2)
    )
    second = await office.saved(
        person,
        worked(activity, 0),
        worked(activity, 1, 300),
        version=first["version"],
    )
    assert second["id"] == first["id"]
    assert second["version"] == first["version"] + 1
    assert [each[2] for each in entries(second)] == [480, 300]
    # Only what changed was written, so the audit trail says what did.
    session, sheet_id = office.agenda.session, uuid.UUID(first["id"])
    assert await audited_actions(session, "timesheets.entry", sheet_id) == [
        *["timesheets.entry.created"] * 3,
        "timesheets.entry.updated",
        "timesheets.entry.deleted",
    ]


async def test_a_week_can_be_emptied_again(
    office: Office, person: Person, activity: uuid.UUID
) -> None:
    sheet = await office.saved(person, worked(activity))
    emptied = await office.saved(person, version=sheet["version"])
    assert (emptied["entries"], emptied["minutes"]) == ([], 0)
    assert emptied["version"] == sheet["version"] + 1


async def test_a_week_that_changed_elsewhere_is_not_overwritten(
    office: Office, person: Person, activity: uuid.UUID
) -> None:
    """Saved on two devices: the second one hasn't seen what the first did."""
    first = await office.saved(person, worked(activity, 0))
    for version in (None, first["version"] + 1):
        refused = await office.save(person, worked(activity, 1), version=version)
        assert error_code(refused) == (409, "version_conflict")
    late = await office.save(person, worked(activity, 8), version=1, number=-7)
    assert error_code(late) == (409, "version_conflict")  # That week never had a sheet.
    assert entries((await office.week(person))["timesheet"]) == entries(first)


async def test_the_same_entries_again_change_nothing(
    office: Office, person: Person, activity: uuid.UUID, approver: Person
) -> None:
    """A draft kept on a device may arrive late, and more than once."""
    sent = (worked(activity, 1), worked(activity, 0, 60))
    first = await office.saved(person, *sent)
    for version in (None, first["version"], 7):
        assert await office.saved(person, *sent, version=version) == first
    in_review = await office.done(person, first, "submit")
    again = await office.save(person, *sent)
    assert again.status_code == 200, again.text
    assert again.json()["can_change"] is False
    assert again.json()["timesheet"]["version"] == in_review["version"]


async def test_nothing_changes_while_it_is_decided_or_once_it_is_approved(
    office: Office, person: Person, activity: uuid.UUID, approver: Person
) -> None:
    sheet = await office.sent(person, worked(activity))
    for _ in range(2):
        week = await office.week(person)
        assert week["can_change"] is False
        refused = await office.save(person, worked(activity, 1), version=week["version"])
        assert error_code(refused) == (409, "invalid_state_transition")
        await office.decide(approver) if sheet["status"] == "in_review" else None
        sheet = await office.read(person, sheet)
    assert sheet["status"] == "approved"
    assert entries(sheet) == [(str(day(0)), str(activity), 480, None)]


@pytest.mark.parametrize("number", [5, -1, 7])
async def test_only_days_of_the_week_that_have_begun(
    office: Office, person: Person, activity: uuid.UUID, number: int
) -> None:
    """Tomorrow, and days of other weeks."""
    refused = await office.save(person, worked(activity, 4), worked(activity, number))
    assert error_code(refused) == (422, "validation_error")
    [detail] = refused.json()["error"]["details"]
    assert (detail["field"], detail["code"]) == ("entries.1.work_date", "out_of_range")
    assert detail["params"] == {"min": str(day(0)), "max": str(day(4))}
    assert (await office.week(person))["timesheet"] is None


async def test_today_is_the_organizations(
    office: Office, person: Person, activity: uuid.UUID
) -> None:
    """Half an hour into Friday in Cairo, which is still Thursday in UTC."""
    office.now = at("5 00:30")
    await office.saved(person, worked(activity, 5, 30))


async def test_a_week_to_come_waits(office: Office, person: Person, activity: uuid.UUID) -> None:
    assert (await office.week(person, 7))["can_change"] is False
    refused = await office.save(person, worked(activity, 7), number=7)
    assert field_errors(refused) == {("day", "out_of_range")}
    office.now = at("7 08:00")
    await office.saved(person, worked(activity, 7, 1), number=7)
    # The one before it can still be filled in, however late.
    await office.saved(person, worked(activity, 4))


async def test_only_while_they_work_here(
    office: Office, person: Person, activity: uuid.UUID
) -> None:
    session = office.agenda.session
    await set_joined_on(session, person.employee_id, day(2))
    refused = await office.save(person, worked(activity, 1), worked(activity, 2))
    assert field_errors(refused) == {("entries.0.work_date", "out_of_range")}
    await office.saved(person, worked(activity, 2))
    assert (await office.week(person, -1))["can_change"] is False
    before = await office.save(person, worked(activity, -1), number=-1)
    [detail] = before.json()["error"]["details"]
    assert (detail["field"], detail["params"]) == (
        "day",
        {"min": str(day(2)), "max": str(day(4))},
    )
    await set_status(session, person.employee_id, "left", left_on=day(3))
    gone = await office.client.get(f"{WEEKS}/{day(0)}", headers=office.caller(person).headers)
    assert error_code(gone) == (403, "permission_denied")  # No member any more.


@pytest.mark.parametrize(
    ("joined_on", "left_on", "expected"),
    [
        (day(-9), None, DaysWorked(day(0), day(6))),
        (day(2), None, DaysWorked(day(2), day(6))),
        (day(-9), day(3), DaysWorked(day(0), day(3))),
    ],
)
def test_the_days_of_a_week_that_somebody_worked(
    joined_on: date, left_on: date | None, expected: DaysWorked
) -> None:
    """Seen two weeks later."""
    days = DaysWorked.of(Week(day(0)), employed(joined_on, left_on), day(20))
    assert (days, days.any) == (expected, True)


def test_a_week_after_somebody_left_has_no_days() -> None:
    assert not DaysWorked.of(Week(day(0)), employed(day(-9), day(-1)), day(20)).any


async def test_a_day_has_24_hours(office: Office, person: Person, activity: uuid.UUID) -> None:
    """The entry that goes beyond them says what was left for it."""
    refused = await office.save(
        person,
        worked(activity, 0, 1000),
        worked(activity, 1, 1440),
        worked(activity, 0, 441),
        worked(activity, 0, 10),
    )
    details = [
        (each["field"], each["code"], each["params"]) for each in refused.json()["error"]["details"]
    ]
    assert details == [
        ("entries.2.minutes", "out_of_range", {"max": 440}),
        ("entries.3.minutes", "out_of_range", {"max": 0}),
    ]
    await office.saved(person, worked(activity, 0, 1000), worked(activity, 0, 440))


@pytest.mark.parametrize(
    ("changes", "field"),
    [
        ({"minutes": 0}, "entries.0.minutes"),
        ({"minutes": 1441}, "entries.0.minutes"),
        ({"minutes": "7.5"}, "entries.0.minutes"),
        ({"note": "x" * 501}, "entries.0.note"),
        ({"note": "   "}, "entries.0.note"),
        ({"activity_code_id": str(uuid.uuid7())}, "entries.0.activity_code_id"),
        ({"cost_center_id": str(uuid.uuid7())}, "entries.0.cost_center_id"),
    ],
)
async def test_what_an_entry_cannot_be(
    office: Office, person: Person, activity: uuid.UUID, changes: dict[str, Any], field: str
) -> None:
    refused = await office.save(person, worked(activity) | changes)
    assert refused.status_code == 422
    assert {name for name, _ in field_errors(refused)} == {field}


async def test_a_week_has_so_many_entries(
    office: Office, person: Person, activity: uuid.UUID
) -> None:
    many = [worked(activity, minutes=1)] * (MAX_ENTRIES + 1)
    refused = await office.save(person, *many)
    assert {name for name, _ in field_errors(refused)} == {"entries"}
    await office.saved(person, *many[1:])


async def test_what_is_no_longer_active_stays_where_it_was(
    office: Office, person: Person, activity: uuid.UUID, hr: Caller
) -> None:
    """It can't be chosen any more, except by the sheet that has it."""
    closed = await office.cost_center(status="inactive")
    refused = await office.save(person, worked(activity, cost_center_id=str(closed)))
    assert field_errors(refused) == {("entries.0.cost_center_id", "inactive_reference")}
    center = await office.cost_center()
    sheet = await office.saved(person, worked(activity, cost_center_id=str(center)))
    off = await office.post(f"{ACTIVITIES}/{activity}/actions/deactivate", hr, {"version": 1})
    assert off.status_code == 200, off.text
    (await office.agenda.session.get_one(CostCenter, center)).status = RecordStatus.INACTIVE
    await office.agenda.session.commit()
    again = (worked(activity, 0, 60), worked(activity, 1, 60))
    moved = worked(activity, 1, 60, cost_center_id=str(center))
    sheet = await office.saved(person, again[0], moved, version=sheet["version"])
    assert sheet["minutes"] == 120
    colleague = await office.person()
    refused = await office.save(colleague, *again)
    assert field_errors(refused) == {
        ("entries.0.activity_code_id", "inactive_reference"),
        ("entries.1.activity_code_id", "inactive_reference"),
    }


async def test_everybody_has_their_own(office: Office, person: Person, activity: uuid.UUID) -> None:
    await office.saved(person, worked(activity))
    colleague = await office.person()
    assert (await office.week(colleague))["timesheet"] is None
    assert (await office.get(OWN_SHEETS, colleague))["items"] == []
