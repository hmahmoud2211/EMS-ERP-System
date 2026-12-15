"""Every endpoint of the module, with the permission it needs and a valid request for it (D-057).

The permission and isolation matrices run over this table, and a test checks that it matches the
module's routes exactly, so a new endpoint can't ship without both tests.
"""

import uuid
from dataclasses import fields

from app.modules.audit import permissions
from app.modules.audit.tests.factories import AuditRecords
from tests.support.api import Endpoint

type AuditEndpoint = Endpoint[AuditRecords]

TRAIL = "/api/v1/audit-events"
SECURITY_EVENTS = "/api/v1/security-events"
LOGIN_EVENTS = "/api/v1/login-events"
VERIFY = f"{TRAIL}/actions/verify-chain"


def placeholder_records() -> AuditRecords:
    """Random ids, for requests that are refused before any record is looked up."""
    return AuditRecords(*(uuid.uuid7() for _ in fields(AuditRecords)))


ENDPOINTS: list[AuditEndpoint] = [
    Endpoint("GET", TRAIL, permissions.VIEW, "event"),
    Endpoint("GET", f"{TRAIL}/{{id}}", permissions.VIEW, "event"),
    Endpoint("POST", VERIFY, permissions.VIEW, "event"),
    Endpoint("GET", SECURITY_EVENTS, permissions.SECURITY_EVENTS_VIEW, "security_event"),
    Endpoint(
        "GET", f"{SECURITY_EVENTS}/{{id}}", permissions.SECURITY_EVENTS_VIEW, "security_event"
    ),
    Endpoint("GET", LOGIN_EVENTS, permissions.LOGIN_HISTORY_VIEW, "login_event"),
    Endpoint("GET", f"{LOGIN_EVENTS}/{{id}}", permissions.LOGIN_HISTORY_VIEW, "login_event"),
]
