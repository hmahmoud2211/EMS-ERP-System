"""Every endpoint of the module, with its access rule and a valid request for it (D-057).

The records are one organization's. Nothing has the shift and the schedule that the table acts on,
so both can be deleted; the assignments have others.
"""

import uuid
from dataclasses import dataclass
from typing import Any, Final

from app.modules.approvals.tests.support import Person
from app.modules.attendance import permissions
from app.modules.attendance.tests.support import (
    OWN_WORK_DAYS,
    SCHEDULE_ASSIGNMENTS,
    SCHEDULES,
    SHIFT_ASSIGNMENTS,
    SHIFTS,
    WORK_DAYS,
    Workforce,
    day,
)
from tests.support.api import MEMBER, Endpoint


@dataclass(frozen=True)
class AttendanceRecords:
    person: Person
    shift_id: uuid.UUID
    work_schedule_id: uuid.UUID
    schedule_assignment_id: uuid.UUID
    shift_assignment_id: uuid.UUID

    def id_of(self, resource: str) -> uuid.UUID:
        if resource == "employee":
            return self.person.employee_id
        value: uuid.UUID = getattr(self, f"{resource}_id")
        return value


def placeholder_records() -> AttendanceRecords:
    """Random ids, for requests that are refused before any record is looked up."""
    ids = [uuid.uuid7() for _ in range(4)]
    return AttendanceRecords(Person(uuid.uuid7(), uuid.uuid7()), *ids)


async def attendance_records(workforce: Workforce) -> AttendanceRecords:
    person = await workforce.person()
    schedule_id = await workforce.week()
    return AttendanceRecords(
        person,
        await workforce.shift(),
        await workforce.week(),
        await workforce.assigned(person, schedule_id, day(0)),
        await workforce.given(person, None, day(1)),
    )


type AttendanceEndpoint = Endpoint[AttendanceRecords]


def _shift(_: AttendanceRecords) -> dict[str, Any]:
    return {
        "code": "NIGHT",
        "name_en": "Synthetic night",
        "start_time": "20:00",
        "end_time": "08:00",
    }


def _schedule(records: AttendanceRecords) -> dict[str, Any]:
    days = [{"day": 1, "shift_id": str(records.shift_id)}]
    return {"code": "MONDAYS", "name_en": "Synthetic Mondays", "days": days}


def _assign_schedule(records: AttendanceRecords) -> dict[str, Any]:
    return {
        "employee_ids": [str(records.person.employee_id)],
        "work_schedule_id": str(records.work_schedule_id),
        "starts_on": day(30).isoformat(),
    }


def _assign_shift(records: AttendanceRecords) -> dict[str, Any]:
    return {
        "employee_ids": [str(records.person.employee_id)],
        "shift_id": str(records.shift_id),
        "starts_on": day(5).isoformat(),
        "ends_on": day(5).isoformat(),
    }


def _unchanged(_: AttendanceRecords) -> dict[str, Any]:
    return {"version": 1}


def _renamed(_: AttendanceRecords) -> dict[str, Any]:
    return {"version": 1, "name_ar": "تجريبي"}


def _ended(_: AttendanceRecords) -> dict[str, Any]:
    return {"version": 1, "ends_on": day(20).isoformat()}


VIEW, MANAGE = permissions.VIEW, permissions.SCHEDULES_MANAGE
DAYS = f"start_date={day(0)}&end_date={day(6)}"


def _catalog(path: str, resource: str, create: Any) -> list[AttendanceEndpoint]:
    item = f"{path}/{{id}}"
    return [
        Endpoint("GET", path, VIEW, resource),
        Endpoint("GET", item, VIEW, resource),
        Endpoint("POST", path, MANAGE, resource, create),
        Endpoint("PATCH", item, MANAGE, resource, _renamed),
        Endpoint("POST", f"{item}/actions/activate", MANAGE, resource, _unchanged),
        Endpoint("POST", f"{item}/actions/deactivate", MANAGE, resource, _unchanged),
        Endpoint("DELETE", item, MANAGE, resource),
    ]


ENDPOINTS: Final[list[AttendanceEndpoint]] = [
    *_catalog(SHIFTS, "shift", _shift),
    *_catalog(SCHEDULES, "work_schedule", _schedule),
    Endpoint("GET", SCHEDULE_ASSIGNMENTS, VIEW, "schedule_assignment"),
    Endpoint("POST", SCHEDULE_ASSIGNMENTS, MANAGE, "schedule_assignment", _assign_schedule),
    Endpoint("PATCH", f"{SCHEDULE_ASSIGNMENTS}/{{id}}", MANAGE, "schedule_assignment", _ended),
    Endpoint("DELETE", f"{SCHEDULE_ASSIGNMENTS}/{{id}}", MANAGE, "schedule_assignment"),
    Endpoint("GET", SHIFT_ASSIGNMENTS, VIEW, "shift_assignment"),
    Endpoint("POST", SHIFT_ASSIGNMENTS, MANAGE, "shift_assignment", _assign_shift),
    Endpoint("DELETE", f"{SHIFT_ASSIGNMENTS}/{{id}}", MANAGE, "shift_assignment"),
    Endpoint("GET", WORK_DAYS, VIEW, "employee", query=f"employee_id={{id}}&{DAYS}"),
]

# One's own days need no permission: `test_work_days_api.py`.
OWN_ENDPOINT: Final[AttendanceEndpoint] = Endpoint(
    "GET", OWN_WORK_DAYS, MEMBER, "employee", query=DAYS
)
