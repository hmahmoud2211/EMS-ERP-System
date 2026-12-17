"""Every endpoint of the module, with its access rule and a valid request for it (D-057).

The records are one organization's. No sheet has the activity code that the table acts on, so it can
be deleted. The sheet is the person's, approved, so that it can be opened again.
"""

import uuid
from dataclasses import dataclass
from typing import Any, Final

from app.modules.approvals.tests.support import Person
from app.modules.attendance.tests.support import day
from app.modules.calendar.tests.support import Agenda
from app.modules.timesheets import permissions
from app.modules.timesheets.enums import TimesheetStatus
from app.modules.timesheets.models import ActivityCode, Timesheet, TimesheetEntry
from app.modules.timesheets.tests.support import (
    ACTIVITIES,
    BOARD,
    OWN_SHEETS,
    SETTINGS,
    SHEETS,
    WEEKS,
    worked,
)
from tests.support.api import MEMBER, Endpoint


@dataclass(frozen=True)
class SheetRecords:
    person: Person
    # One that no sheet has.
    activity_code_id: uuid.UUID
    used_activity_id: uuid.UUID
    timesheet_id: uuid.UUID

    def id_of(self, resource: str) -> uuid.UUID:
        # The board and the weeks are by employee, and the settings are the organization's.
        if resource in {"board", "settings", "week"}:
            return self.person.employee_id
        value: uuid.UUID = getattr(self, f"{resource}_id")
        return value


def placeholder_records() -> SheetRecords:
    """Random ids, for requests that are refused before any record is looked up."""
    ids = [uuid.uuid7() for _ in range(3)]
    return SheetRecords(Person(uuid.uuid7(), uuid.uuid7()), *ids)


async def sheet_records(agenda: Agenda) -> SheetRecords:
    """Somebody whose hour of the Sunday was approved."""
    person = await agenda.person()
    keys: dict[str, Any] = {"organization_id": agenda.organization_id}
    unused, used = (
        ActivityCode(
            id=uuid.uuid7(), code=uuid.uuid4().hex[:12].upper(), name_en="Synthetic", **keys
        )
        for _ in range(2)
    )
    sheet = Timesheet(
        id=uuid.uuid7(),
        number=f"TSH-{uuid.uuid4().hex[:8]}",
        employee_id=person.employee_id,
        week_starts_on=day(0),
        status=TimesheetStatus.APPROVED,
        **keys,
    )
    ids = [unused.id, used.id, sheet.id]
    agenda.session.add_all([unused, used, sheet])
    await agenda.session.flush()
    agenda.session.add(
        TimesheetEntry(
            timesheet_id=sheet.id,
            position=1,
            work_date=day(0),
            activity_code_id=used.id,
            minutes=60,
            **keys,
        )
    )
    await agenda.session.commit()
    return SheetRecords(person, *ids)


type SheetEndpoint = Endpoint[SheetRecords]


def _activity(_: SheetRecords) -> dict[str, Any]:
    return {"code": "DESIGN", "name_en": "Synthetic design"}


def _renamed(_: SheetRecords) -> dict[str, Any]:
    return {"version": 1, "name_ar": "تجريبي"}


def _unchanged(_: SheetRecords) -> dict[str, Any]:
    return {"version": 1}


def _settings(_: SheetRecords) -> dict[str, Any]:
    return {"week_start": 7}


def _week(records: SheetRecords) -> dict[str, Any]:
    return {"entries": [worked(records.activity_code_id)]}


def _reason(_: SheetRecords) -> dict[str, Any]:
    return {"version": 1, "reason": "Synthetic reason"}


VIEW, MANAGE, REOPEN = permissions.VIEW, permissions.ACTIVITIES_MANAGE, permissions.REOPEN
_ACTIVITY, _SHEET, _WEEK = f"{ACTIVITIES}/{{id}}", f"{SHEETS}/{{id}}", f"{WEEKS}/{day(0)}"

ENDPOINTS: Final[list[SheetEndpoint]] = [
    Endpoint("POST", ACTIVITIES, MANAGE, "activity_code", _activity),
    Endpoint("PATCH", _ACTIVITY, MANAGE, "activity_code", _renamed),
    Endpoint("POST", f"{_ACTIVITY}/actions/activate", MANAGE, "activity_code", _unchanged),
    Endpoint("POST", f"{_ACTIVITY}/actions/deactivate", MANAGE, "activity_code", _unchanged),
    Endpoint("DELETE", _ACTIVITY, MANAGE, "activity_code"),
    Endpoint("GET", SETTINGS, VIEW, "settings"),
    Endpoint("PUT", SETTINGS, MANAGE, "settings", _settings),
    Endpoint("GET", SHEETS, VIEW, "timesheet"),
    Endpoint("GET", BOARD, VIEW, "board", query=f"date={day(0)}"),
    Endpoint("POST", f"{_SHEET}/actions/reopen", REOPEN, "timesheet", _reason),
]

# What one fills a sheet in with, and what is one's own, need no permission. Who reads a sheet, and
# who sends it, is tested with it.
OWN_ENDPOINTS: Final[list[SheetEndpoint]] = [
    Endpoint("GET", ACTIVITIES, MEMBER, "activity_code"),
    Endpoint("GET", _ACTIVITY, MEMBER, "activity_code"),
    Endpoint("GET", OWN_SHEETS, MEMBER, "timesheet"),
    Endpoint("GET", _WEEK, MEMBER, "week"),
    Endpoint("PUT", _WEEK, MEMBER, "week", _week),
    Endpoint("GET", _SHEET, MEMBER, "timesheet"),
    Endpoint("POST", f"{_SHEET}/actions/submit", MEMBER, "timesheet", _unchanged),
    Endpoint("POST", f"{_SHEET}/actions/withdraw", MEMBER, "timesheet", _unchanged),
]
