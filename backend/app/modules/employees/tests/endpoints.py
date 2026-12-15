"""Every endpoint of the module, with the permission it needs and a valid request for it (D-057).

The permission and isolation matrices run over this table, and a test checks that it matches the
module's routes exactly, so a new endpoint can't ship without both tests.
"""

import uuid
from dataclasses import fields
from typing import Any

from app.modules.employees import permissions
from app.modules.employees.tests.factories import StaffRecords
from tests.support.api import Endpoint

type StaffEndpoint = Endpoint[StaffRecords]

EMPLOYEES = "/api/v1/employees"
DIRECTORY = "/api/v1/employee-directory"
_EMPLOYEE = f"{EMPLOYEES}/{{id}}"
_ENTRY = f"{DIRECTORY}/{{id}}"


def placeholder_records() -> StaffRecords:
    """Random ids, for requests that are refused before any record is looked up."""
    return StaffRecords(*(uuid.uuid7() for _ in fields(StaffRecords)))


def new_hire(records: StaffRecords) -> dict[str, Any]:
    """A valid new employee in the records' structure, reporting to their employee."""
    return {
        "employee_code": "SYN-NEW",
        "full_name_en": "Synthetic New Hire",
        "full_name_ar": "موظف جديد تجريبي",
        "work_email": "new.hire@example.com",
        "branch_id": str(records.branch_id),
        "department_id": str(records.department_id),
        "team_id": str(records.team_id),
        "job_position_id": str(records.position_id),
        "manager_employee_id": str(records.employee_id),
        "joined_on": "2026-03-01",
    }


def _version(_: StaffRecords) -> dict[str, Any]:
    return {"version": 1}


ENDPOINTS: list[StaffEndpoint] = [
    Endpoint("GET", EMPLOYEES, permissions.VIEW, "employee"),
    Endpoint("GET", _EMPLOYEE, permissions.VIEW, "employee"),
    Endpoint("POST", EMPLOYEES, permissions.CREATE, "employee", new_hire),
    Endpoint(
        "PATCH",
        _EMPLOYEE,
        permissions.UPDATE,
        "employee",
        lambda _: {"version": 1, "work_phone": "+20 100 000 0001"},
    ),
    Endpoint("DELETE", _EMPLOYEE, permissions.DELETE, "employee"),
    Endpoint("POST", f"{_EMPLOYEE}/actions/suspend", permissions.UPDATE, "employee", _version),
    Endpoint("POST", f"{_EMPLOYEE}/actions/reinstate", permissions.UPDATE, "employee", _version),
    Endpoint(
        "POST",
        f"{_EMPLOYEE}/actions/end-employment",
        permissions.UPDATE,
        "employee",
        lambda _: {"version": 1, "left_on": "2026-06-30"},
    ),
    Endpoint("GET", DIRECTORY, permissions.DIRECTORY_VIEW, "employee"),
    Endpoint("GET", _ENTRY, permissions.DIRECTORY_VIEW, "employee"),
    Endpoint("GET", f"{_ENTRY}/reporting-line", permissions.DIRECTORY_VIEW, "employee"),
]
LISTS = [endpoint for endpoint in ENDPOINTS if endpoint.kind == "list"]
RECORD_ENDPOINTS = [endpoint for endpoint in ENDPOINTS if endpoint.kind == "record"]
