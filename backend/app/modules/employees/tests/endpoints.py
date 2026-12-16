"""Every endpoint of the module, with the permission it needs and a valid request for it (D-057).

The permission and isolation matrices run over this table, and a test checks that it matches the
module's routes exactly, so a new endpoint can't ship without both tests.
"""

import uuid
from dataclasses import fields
from typing import Any

from app.modules.employees import permissions
from app.modules.employees.tests.factories import StaffRecords
from app.modules.employees.tests.profiles import CONTACT, PERSONAL, ProfileRecords, terms
from tests.support.api import Endpoint

type StaffEndpoint = Endpoint[ProfileRecords]

EMPLOYEES = "/api/v1/employees"
DIRECTORY = "/api/v1/employee-directory"
ONBOARDINGS = "/api/v1/employee-onboardings"
TYPES = "/api/v1/employment-types"
_EMPLOYEE = f"{EMPLOYEES}/{{id}}"
_ENTRY = f"{DIRECTORY}/{{id}}"
_TYPE = f"{TYPES}/{{id}}"
# Under the colleague, who has a contract and a contact.
CONTRACTS = f"{EMPLOYEES}/{{parent}}/contracts"
CONTACTS = f"{EMPLOYEES}/{{parent}}/emergency-contacts"


def placeholder_records() -> ProfileRecords:
    """Random ids, for requests that are refused before any record is looked up."""
    return ProfileRecords(*(uuid.uuid7() for _ in fields(ProfileRecords)))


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


def onboarding(records: ProfileRecords, **parts: Any) -> dict[str, Any]:
    """A new employee with everything onboarding takes. `starts_on` is left to `joined_on`."""
    contract = terms(records)
    del contract["starts_on"]
    body = {
        "employee": new_hire(records),
        "contract": contract,
        "personal_details": dict(PERSONAL),
        "emergency_contacts": [dict(CONTACT)],
    }
    return body | parts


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
    Endpoint("POST", ONBOARDINGS, permissions.CREATE, "employee", onboarding),
    Endpoint("GET", TYPES, permissions.CONTRACTS_VIEW, "employment_type"),
    Endpoint("GET", _TYPE, permissions.CONTRACTS_VIEW, "employment_type"),
    Endpoint(
        "POST",
        TYPES,
        permissions.EMPLOYMENT_TYPES_MANAGE,
        "employment_type",
        lambda _: {"code": "SYN-NEW", "name_en": "Synthetic new type"},
    ),
    Endpoint(
        "PATCH",
        _TYPE,
        permissions.EMPLOYMENT_TYPES_MANAGE,
        "employment_type",
        lambda _: {"version": 1, "name_en": "Synthetic renamed"},
    ),
    Endpoint(
        "POST",
        f"{_TYPE}/actions/activate",
        permissions.EMPLOYMENT_TYPES_MANAGE,
        "employment_type",
        _version,
    ),
    Endpoint(
        "POST",
        f"{_TYPE}/actions/deactivate",
        permissions.EMPLOYMENT_TYPES_MANAGE,
        "employment_type",
        _version,
    ),
    Endpoint("DELETE", _TYPE, permissions.EMPLOYMENT_TYPES_MANAGE, "employment_type"),
    Endpoint("GET", CONTRACTS, permissions.CONTRACTS_VIEW, "contract", parent="colleague"),
    Endpoint(
        "GET", f"{CONTRACTS}/{{id}}", permissions.CONTRACTS_VIEW, "contract", parent="colleague"
    ),
    Endpoint(
        "POST",
        CONTRACTS,
        permissions.CONTRACTS_MANAGE,
        "contract",
        lambda records: terms(records, starts_on="2025-01-01", ends_on="2025-12-31"),
        parent="colleague",
    ),
    Endpoint(
        "PATCH",
        f"{CONTRACTS}/{{id}}",
        permissions.CONTRACTS_MANAGE,
        "contract",
        lambda _: {"version": 1, "notice_days": 60},
        parent="colleague",
    ),
    Endpoint(
        "DELETE",
        f"{CONTRACTS}/{{id}}",
        permissions.CONTRACTS_MANAGE,
        "contract",
        parent="colleague",
    ),
    Endpoint("GET", f"{_EMPLOYEE}/personal-details", permissions.PERSONAL_DETAILS_VIEW, "employee"),
    Endpoint(
        "PATCH",
        f"{_EMPLOYEE}/personal-details",
        permissions.PERSONAL_DETAILS_MANAGE,
        "employee",
        lambda _: {"version": 0, "gender": "male"},
    ),
    Endpoint("GET", f"{_EMPLOYEE}/national-id", permissions.NATIONAL_ID_VIEW, "employee"),
    Endpoint("GET", CONTACTS, permissions.PERSONAL_DETAILS_VIEW, "contact", parent="colleague"),
    Endpoint(
        "POST",
        CONTACTS,
        permissions.PERSONAL_DETAILS_MANAGE,
        "contact",
        lambda _: dict(CONTACT),
        parent="colleague",
    ),
    Endpoint(
        "PATCH",
        f"{CONTACTS}/{{id}}",
        permissions.PERSONAL_DETAILS_MANAGE,
        "contact",
        lambda _: {"version": 1, "phone": "+20 100 000 0009"},
        parent="colleague",
    ),
    Endpoint(
        "DELETE",
        f"{CONTACTS}/{{id}}",
        permissions.PERSONAL_DETAILS_MANAGE,
        "contact",
        parent="colleague",
    ),
]
LISTS = [endpoint for endpoint in ENDPOINTS if endpoint.kind == "list"]
# What belongs to an employee: the employee is looked up first.
OWNED = [endpoint for endpoint in ENDPOINTS if endpoint.parent is not None]
RECORD_ENDPOINTS = [endpoint for endpoint in ENDPOINTS if endpoint.kind == "record"]
