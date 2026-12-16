"""Every endpoint of the module, with the permission it needs and a valid request for it.

The permission and isolation matrices run over this table, and a test checks that it matches the
module's routes exactly, so a new endpoint can't ship without both tests.
"""

import uuid
from collections.abc import Callable
from dataclasses import fields
from typing import Any

from app.modules.organizations import permissions
from app.modules.organizations.tests.factories import OrgRecords
from tests.support.api import Endpoint

type Body = Callable[[OrgRecords], dict[str, Any]]
type OrgEndpoint = Endpoint[OrgRecords]


def placeholder_records() -> OrgRecords:
    """Random ids, for requests that are refused before any record is looked up."""
    return OrgRecords(*(uuid.uuid7() for _ in fields(OrgRecords)))


def _version(_: OrgRecords) -> dict[str, Any]:
    return {"version": 1}


def _endpoints(
    resource: str, prefix: str, permission: str, create: Body, update: Body, *, delete: bool = True
) -> list[OrgEndpoint]:
    item = f"/api/v1/{prefix}/{{id}}"
    collection = f"/api/v1/{prefix}"
    endpoints = [
        Endpoint("GET", collection, permissions.VIEW, resource),
        Endpoint("GET", item, permissions.VIEW, resource),
        Endpoint("POST", collection, permission, resource, create),
        Endpoint("PATCH", item, permission, resource, update),
        Endpoint("POST", f"{item}/actions/activate", permission, resource, _version),
        Endpoint("POST", f"{item}/actions/deactivate", permission, resource, _version),
    ]
    if delete:
        endpoints.append(Endpoint("DELETE", item, permission, resource))
    return endpoints


ORGANIZATION_BODY = {
    "code": "SYN-NEW",
    "legal_name_en": "Synthetic New Company (test data)",
    "country_code": "EG",
    "base_currency_code": "EGP",
    "timezone": "Africa/Cairo",
    "default_locale": "en",
    "fiscal_year_start_month": 7,
}

ORGANIZATION_ENDPOINTS = [
    endpoint
    for endpoint in _endpoints(
        "organization",
        "organizations",
        permissions.UPDATE,
        lambda _: ORGANIZATION_BODY,
        lambda _: {"version": 1, "trade_name_en": "Synthetic Trade Name"},
        delete=False,
    )
    if endpoint.kind != "create"
] + [
    Endpoint(
        "POST",
        "/api/v1/organizations",
        permissions.CREATE,
        "organization",
        lambda _: ORGANIZATION_BODY,
    )
]

ENDPOINTS: list[OrgEndpoint] = [
    *ORGANIZATION_ENDPOINTS,
    *_endpoints(
        "branch",
        "branches",
        permissions.BRANCHES_MANAGE,
        lambda _: {"code": "BR-NEW", "name_en": "Synthetic New Branch"},
        lambda _: {"version": 1, "city": "Synthetic City"},
    ),
    *_endpoints(
        "department",
        "departments",
        permissions.DEPARTMENTS_MANAGE,
        lambda r: {
            "code": "DEP-NEW",
            "name_en": "Synthetic Unit",
            "parent_id": str(r.department_id),
            "branch_id": str(r.branch_id),  # The parent is limited to this branch.
        },
        lambda _: {"version": 1, "name_ar": "قسم تجريبي"},
    ),
    *_endpoints(
        "team",
        "teams",
        permissions.TEAMS_MANAGE,
        lambda r: {
            "code": "TEAM-NEW",
            "name_en": "Synthetic Crew",
            "department_id": str(r.department_id),
        },
        lambda _: {"version": 1, "name_en": "Synthetic Crew 2"},
    ),
    *_endpoints(
        "position",
        "job-positions",
        permissions.POSITIONS_MANAGE,
        lambda r: {
            "code": "POS-NEW",
            "title_en": "Synthetic Role",
            "department_id": str(r.department_id),
        },
        lambda _: {"version": 1, "grade": "G5"},
    ),
    *_endpoints(
        "cost_center",
        "cost-centers",
        permissions.COST_CENTERS_MANAGE,
        lambda r: {
            "code": "CC-NEW",
            "name_en": "Synthetic Costs",
            "parent_id": str(r.cost_center_id),
        },
        lambda _: {"version": 1, "name_ar": "مركز تجريبي"},
    ),
    *_endpoints(
        "business_location",
        "business-locations",
        permissions.LOCATIONS_MANAGE,
        lambda r: {
            "code": "LOC-NEW",
            "name_en": "Synthetic Site",
            "branch_id": str(r.branch_id),
        },
        lambda _: {"version": 1, "radius_meters": 300},
    ),
]

LISTS = [endpoint for endpoint in ENDPOINTS if endpoint.kind == "list"]
CREATES = [endpoint for endpoint in ENDPOINTS if endpoint.kind == "create"]
RECORD_ENDPOINTS = [endpoint for endpoint in ENDPOINTS if endpoint.kind == "record"]
