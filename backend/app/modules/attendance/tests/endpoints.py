"""Every endpoint of the module, with its access rule and a valid request for it (D-057).

The records are one organization's. Nothing has the shift and the schedule that the table acts on,
so both can be deleted; the assignments have others. The correction and the overtime were asked for
by the person, and nobody is there to approve them.
"""

import uuid
from dataclasses import dataclass
from datetime import date
from typing import Any, Final

from app.modules.approvals.interface import InstanceStatus
from app.modules.approvals.tests.support import Person
from app.modules.attendance import permissions
from app.modules.attendance.enums import CorrectionOrigin
from app.modules.attendance.models import AttendanceCorrection, OvertimeRequest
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
from app.modules.attendance.tests.timeclock import (
    ATTENDANCE_DAYS,
    BOARD,
    CORRECTIONS,
    ENTRIES,
    NOW,
    OVERTIME_REQUESTS,
    OWN_DAYS,
    REPORT,
    SETTINGS,
)
from tests.support.api import MEMBER, Endpoint

# Over by the time the tests run, and after everybody joined.
PASSED: Final = date(2026, 3, 1)


@dataclass(frozen=True)
class AttendanceRecords:
    person: Person
    shift_id: uuid.UUID
    work_schedule_id: uuid.UUID
    schedule_assignment_id: uuid.UUID
    shift_assignment_id: uuid.UUID
    correction_id: uuid.UUID
    overtime_request_id: uuid.UUID

    def id_of(self, resource: str) -> uuid.UUID:
        # An employee's days have no id of their own here, and neither do the settings.
        if resource in {"employee", "attendance_day", "settings"}:
            return self.person.employee_id
        value: uuid.UUID = getattr(self, f"{resource}_id")
        return value


def placeholder_records() -> AttendanceRecords:
    """Random ids, for requests that are refused before any record is looked up."""
    ids = [uuid.uuid7() for _ in range(6)]
    return AttendanceRecords(Person(uuid.uuid7(), uuid.uuid7()), *ids)


async def attendance_records(workforce: Workforce) -> AttendanceRecords:
    person = await workforce.person()
    schedule_id = await workforce.week()
    asked: dict[str, Any] = {
        "organization_id": workforce.organization_id,
        "employee_id": person.employee_id,
        "work_date": PASSED,
        "reason": "Synthetic reason",
        "status": InstanceStatus.IN_REVIEW,
    }
    number = uuid.uuid4().hex[:8]
    correction = AttendanceCorrection(
        id=uuid.uuid7(), origin=CorrectionOrigin.REQUEST, number=f"COR-{number}", **asked
    )
    overtime = OvertimeRequest(id=uuid.uuid7(), number=f"OVT-{number}", minutes=60, **asked)
    correction_id, overtime_id = correction.id, overtime.id
    workforce.session.add_all([correction, overtime])
    await workforce.session.commit()
    return AttendanceRecords(
        person,
        await workforce.shift(),
        await workforce.week(),
        await workforce.assigned(person, schedule_id, day(0)),
        await workforce.given(person, None, day(1)),
        correction_id,
        overtime_id,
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


def _entry(records: AttendanceRecords) -> dict[str, Any]:
    return _correction(records) | {"employee_id": str(records.person.employee_id)}


def _correction(_: AttendanceRecords) -> dict[str, Any]:
    return {"work_date": date(2026, 3, 2).isoformat(), "stays": [], "reason": "Synthetic reason"}


def _overtime(_: AttendanceRecords) -> dict[str, Any]:
    return {"work_date": PASSED.isoformat(), "minutes": 60, "reason": "Synthetic reason"}


def _stays_again(_: AttendanceRecords) -> dict[str, Any]:
    return {"version": 1, "stays": [], "reason": "Synthetic reason"}


def _minutes_again(_: AttendanceRecords) -> dict[str, Any]:
    return {"version": 1, "minutes": 30, "reason": "Synthetic reason"}


def _recalculated(records: AttendanceRecords) -> dict[str, Any]:
    period = {"start_date": day(0).isoformat(), "end_date": day(6).isoformat()}
    return {"employee_ids": [str(records.person.employee_id)]} | period


def _settings(_: AttendanceRecords) -> dict[str, Any]:
    return {
        "late_grace_minutes": 5,
        "early_leave_grace_minutes": 5,
        "absences_from": None,
        "correction_days": 31,
        "offline_hours": 72,
        "location_required": False,
    }


def _nothing(_: AttendanceRecords) -> dict[str, Any]:
    return {}


VIEW, MANAGE = permissions.VIEW, permissions.SCHEDULES_MANAGE
RECORDS, POLICIES = permissions.RECORDS_MANAGE, permissions.POLICIES_MANAGE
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
    Endpoint("GET", ATTENDANCE_DAYS, VIEW, "employee", query=f"employee_id={{id}}&{DAYS}"),
    Endpoint(
        "POST", f"{ATTENDANCE_DAYS}/actions/recalculate", RECORDS, "attendance_day", _recalculated
    ),
    Endpoint("GET", BOARD, VIEW, "employee", query=f"date={day(0)}"),
    Endpoint("GET", REPORT, VIEW, "employee", query=DAYS),
    Endpoint("GET", SETTINGS, VIEW, "settings"),
    Endpoint("PUT", SETTINGS, POLICIES, "settings", _settings),
    Endpoint("GET", CORRECTIONS, VIEW, "correction"),
    Endpoint("POST", ENTRIES, RECORDS, "correction", _entry),
    Endpoint("GET", OVERTIME_REQUESTS, VIEW, "overtime_request"),
]


def _requests(path: str, resource: str, create: Any, again: Any) -> list[AttendanceEndpoint]:
    item = f"{path}/{{id}}"
    return [
        Endpoint("GET", path.replace("/v1/", "/v1/me/"), MEMBER, resource),
        Endpoint("POST", path, MEMBER, resource, create),
        Endpoint("GET", item, MEMBER, resource),
        Endpoint("POST", f"{item}/actions/resubmit", MEMBER, resource, again),
        Endpoint("POST", f"{item}/actions/cancel", MEMBER, resource, _unchanged),
    ]


# What is one's own needs no permission. Who reads a request, and who changes it, is tested with it.
OWN_ENDPOINTS: Final[list[AttendanceEndpoint]] = [
    Endpoint("GET", OWN_WORK_DAYS, MEMBER, "employee", query=DAYS),
    Endpoint("GET", OWN_DAYS, MEMBER, "employee", query=DAYS),
    Endpoint("GET", NOW, MEMBER, "employee"),
    Endpoint("POST", f"{NOW}/actions/check-in", MEMBER, "employee", _nothing, keyed=True),
    Endpoint("POST", f"{NOW}/actions/check-out", MEMBER, "employee", _nothing, keyed=True),
    *_requests(CORRECTIONS, "correction", _correction, _stays_again),
    *_requests(OVERTIME_REQUESTS, "overtime_request", _overtime, _minutes_again),
]
