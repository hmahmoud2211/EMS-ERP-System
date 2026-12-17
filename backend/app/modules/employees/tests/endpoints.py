"""Every endpoint of the module, with the permission it needs and a valid request for it (D-057).

The permission and isolation matrices run over this table, and a test checks that it matches the
module's routes exactly, so a new endpoint can't ship without both tests.
"""

import uuid
from collections.abc import Callable
from dataclasses import fields
from typing import Any

from app.modules.employees import permissions
from app.modules.employees.tests.factories import StaffRecords
from app.modules.employees.tests.imports import CHECK, IMPORTS
from app.modules.employees.tests.profiles import (
    BANK_ACCOUNT,
    CERTIFICATION,
    CONTACT,
    EXPERIENCE,
    OTHER_IBAN,
    PERSONAL,
    QUALIFICATION,
    ProfileRecords,
    terms,
)
from tests.support.api import MEMBER, Endpoint

type StaffEndpoint = Endpoint[ProfileRecords]

EMPLOYEES = "/api/v1/employees"
DIRECTORY = "/api/v1/employee-directory"
ONBOARDINGS = "/api/v1/employee-onboardings"
TYPES = "/api/v1/employment-types"
SKILLS = "/api/v1/skills"
OWN_PROFILE = "/api/v1/me/employee-profile"
# What the import endpoints are given: the tests that expect them to succeed upload it first.
IMPORT_FILE_ID = uuid.uuid7()
_EMPLOYEE = f"{EMPLOYEES}/{{id}}"
_ENTRY = f"{DIRECTORY}/{{id}}"
# Under the colleague, who has one of each.
CONTRACTS = f"{EMPLOYEES}/{{parent}}/contracts"
CONTACTS = f"{EMPLOYEES}/{{parent}}/emergency-contacts"
QUALIFICATIONS = f"{EMPLOYEES}/{{parent}}/qualifications"
CERTIFICATIONS = f"{EMPLOYEES}/{{parent}}/certifications"
EXPERIENCES = f"{EMPLOYEES}/{{parent}}/experiences"
EMPLOYEE_SKILLS = f"{EMPLOYEES}/{{parent}}/skills"
BANK_ACCOUNTS = f"{EMPLOYEES}/{{parent}}/bank-accounts"
# Those of them that HR keeps as simple lists: the path of each resource.
PARTS = {
    "contract": CONTRACTS,
    "contact": CONTACTS,
    "qualification": QUALIFICATIONS,
    "certification": CERTIFICATIONS,
    "experience": EXPERIENCES,
    "employee_skill": EMPLOYEE_SKILLS,
    "bank_account": BANK_ACCOUNTS,
}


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


def _import_file(_: StaffRecords) -> dict[str, Any]:
    return {"file_id": str(IMPORT_FILE_ID)}


def _version(_: StaffRecords) -> dict[str, Any]:
    return {"version": 1}


def _catalog(
    path: str, resource: str, view: str, manage: str, new: dict[str, Any]
) -> list[StaffEndpoint]:
    """The endpoints of one of the organization's lists."""
    item = f"{path}/{{id}}"
    return [
        Endpoint("GET", path, view, resource),
        Endpoint("GET", item, view, resource),
        Endpoint("POST", path, manage, resource, lambda _: new),
        Endpoint(
            "PATCH",
            item,
            manage,
            resource,
            lambda _: {"version": 1, "name_en": "Synthetic renamed"},
        ),
        Endpoint("POST", f"{item}/actions/activate", manage, resource, _version),
        Endpoint("POST", f"{item}/actions/deactivate", manage, resource, _version),
        Endpoint("DELETE", item, manage, resource),
    ]


def _part(
    resource: str,
    view: str,
    manage: str,
    new: Callable[[ProfileRecords], dict[str, Any]],
    changes: dict[str, Any],
) -> list[StaffEndpoint]:
    """The endpoints of one kind of what belongs to an employee."""
    path = PARTS[resource]
    item = f"{path}/{{id}}"
    return [
        Endpoint("GET", path, view, resource, parent="colleague"),
        Endpoint("POST", path, manage, resource, new, parent="colleague"),
        Endpoint(
            "PATCH", item, manage, resource, lambda _: {"version": 1, **changes}, parent="colleague"
        ),
        Endpoint("DELETE", item, manage, resource, parent="colleague"),
    ]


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
    Endpoint("POST", CHECK, permissions.CREATE, "employee", _import_file),
    Endpoint("POST", IMPORTS, permissions.CREATE, "employee", _import_file),
    *_catalog(
        TYPES,
        "employment_type",
        permissions.CONTRACTS_VIEW,
        permissions.EMPLOYMENT_TYPES_MANAGE,
        {"code": "SYN-NEW", "name_en": "Synthetic new type"},
    ),
    *_catalog(
        SKILLS,
        "skill",
        permissions.VIEW,
        permissions.SKILLS_MANAGE,
        {"code": "SYN-NEW", "kind": "skill", "name_en": "Synthetic new skill"},
    ),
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
    *_part(
        "contact",
        permissions.PERSONAL_DETAILS_VIEW,
        permissions.PERSONAL_DETAILS_MANAGE,
        lambda _: dict(CONTACT),
        {"phone": "+20 100 000 0009"},
    ),
    *_part(
        "qualification",
        permissions.VIEW,
        permissions.UPDATE,
        lambda _: dict(QUALIFICATION),
        {"title": "Synthetic other degree"},
    ),
    *_part(
        "certification",
        permissions.VIEW,
        permissions.UPDATE,
        lambda _: dict(CERTIFICATION),
        {"issuer": "Synthetic other board"},
    ),
    *_part(
        "experience",
        permissions.VIEW,
        permissions.UPDATE,
        lambda _: dict(EXPERIENCE),
        {"job_title": "Synthetic manager"},
    ),
    *_part(
        "employee_skill",
        permissions.VIEW,
        permissions.UPDATE,
        lambda records: {"skill_id": str(records.skill_id)},
        {"level": "expert"},
    ),
    *_part(
        "bank_account",
        permissions.BANK_ACCOUNTS_VIEW,
        permissions.BANK_ACCOUNTS_MANAGE,
        lambda _: BANK_ACCOUNT | {"number": OTHER_IBAN},
        {"bank_name": "Synthetic other bank"},
    ),
    Endpoint(
        "GET",
        f"{BANK_ACCOUNTS}/{{id}}/number",
        permissions.BANK_ACCOUNTS_VIEW,
        "bank_account",
        parent="colleague",
    ),
    Endpoint(
        "POST",
        f"{BANK_ACCOUNTS}/{{id}}/actions/make-primary",
        permissions.BANK_ACCOUNTS_MANAGE,
        "bank_account",
        _version,
        parent="colleague",
    ),
]
LISTS = [endpoint for endpoint in ENDPOINTS if endpoint.kind == "list"]
# What belongs to an employee: the employee is looked up first.
OWNED = [endpoint for endpoint in ENDPOINTS if endpoint.parent is not None]
RECORD_ENDPOINTS = [endpoint for endpoint in ENDPOINTS if endpoint.kind == "record"]

# One's own profile needs no permission: `test_own_profile_api.py` calls these as the colleague.
OWN_ENDPOINTS: list[StaffEndpoint] = [
    Endpoint("GET", OWN_PROFILE, MEMBER, "employee"),
    Endpoint(
        "PATCH",
        f"{OWN_PROFILE}/contact-details",
        MEMBER,
        "employee",
        lambda _: {"version": 0, "personal_phone": "+20 100 000 0007"},
    ),
    Endpoint(
        "POST", f"{OWN_PROFILE}/emergency-contacts", MEMBER, "contact", lambda _: dict(CONTACT)
    ),
    Endpoint(
        "PATCH",
        f"{OWN_PROFILE}/emergency-contacts/{{id}}",
        MEMBER,
        "contact",
        lambda _: {"version": 1, "name": "Synthetic Renamed"},
    ),
    Endpoint("DELETE", f"{OWN_PROFILE}/emergency-contacts/{{id}}", MEMBER, "contact"),
]
