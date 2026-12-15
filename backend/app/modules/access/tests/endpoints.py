"""Every endpoint of the module, with the permission it needs and a valid request for it (D-057).

The permission and isolation matrices run over this table, and a test checks that it matches the
module's routes exactly, so a new endpoint can't ship without both tests.
"""

import uuid
from dataclasses import fields
from typing import Any

from app.modules.access import permissions
from app.modules.access.tests.factories import AccessRecords
from tests.support.api import Endpoint

type AccessEndpoint = Endpoint[AccessRecords]

PERMISSIONS = "/api/v1/permissions"
ROLES = "/api/v1/roles"
ASSIGNMENTS = "/api/v1/role-assignments"
_ROLE = f"{ROLES}/{{id}}"
_ASSIGNMENT = f"{ASSIGNMENTS}/{{id}}"


def placeholder_records() -> AccessRecords:
    """Random ids, for requests that are refused before any record is looked up."""
    return AccessRecords(*(uuid.uuid7() for _ in fields(AccessRecords)))


def new_role(_: AccessRecords) -> dict[str, Any]:
    return {
        "code": "synthetic_reader",
        "name_en": "Synthetic Reader",
        "permissions": [{"permission": "users.view", "data_scope": "organization"}],
    }


def new_assignment(records: AccessRecords) -> dict[str, Any]:
    """The records' never-assigned role, for their account."""
    return {"user_id": str(records.user_id), "role_id": str(records.role_id)}


ENDPOINTS: list[AccessEndpoint] = [
    Endpoint("GET", PERMISSIONS, permissions.PERMISSIONS_VIEW, "role"),
    Endpoint("GET", ROLES, permissions.ROLES_VIEW, "role"),
    Endpoint("GET", _ROLE, permissions.ROLES_VIEW, "role"),
    Endpoint("POST", ROLES, permissions.ROLES_CREATE, "role", new_role),
    Endpoint(
        "PATCH",
        _ROLE,
        permissions.ROLES_UPDATE,
        "role",
        lambda _: {"version": 1, "name_en": "Synthetic Renamed"},
    ),
    Endpoint("DELETE", _ROLE, permissions.ROLES_DELETE, "role"),
    Endpoint("GET", ASSIGNMENTS, permissions.ASSIGNMENTS_VIEW, "assignment"),
    Endpoint("GET", _ASSIGNMENT, permissions.ASSIGNMENTS_VIEW, "assignment"),
    Endpoint("POST", ASSIGNMENTS, permissions.ASSIGNMENTS_MANAGE, "assignment", new_assignment),
    Endpoint("POST", f"{_ASSIGNMENT}/actions/revoke", permissions.ASSIGNMENTS_MANAGE, "assignment"),
]
# The catalogue and the roles describe access, not anyone's records: no data scope applies.
UNSCOPED = {permissions.PERMISSIONS_VIEW, permissions.ROLES_VIEW}
