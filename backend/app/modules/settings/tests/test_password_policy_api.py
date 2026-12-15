"""`/password-policy`: the organization's security policy (SECURITY §3.1, §3.9; D-074).

How the policy is enforced at sign-in and password change is in `test_policy_enforcement.py`.
"""

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.access.tests.factories import AccessRecords
from app.modules.settings.tests.endpoints import DEFAULT_POLICY_BODY
from app.shared.models.audit import AuditEvent
from tests.support.access import STALE_AUTHENTICATION, Caller, GrantTable
from tests.support.api import error_code, field_errors

POLICY = "/api/v1/password-policy"
DEFAULTS = {
    "min_length": 12,
    "require_upper": False,
    "require_lower": False,
    "require_digit": False,
    "require_symbol": False,
    "max_age_days": None,
    "history_count": 5,
    "lockout_threshold": 10,
    "lockout_minutes": 15,
    "mfa_required": False,
}


async def test_the_defaults_apply_until_the_organization_saves_a_policy(
    client: httpx.AsyncClient, admin: Caller
) -> None:
    response = await client.get(POLICY, headers=admin.headers)
    assert response.status_code == 200
    assert response.json() == DEFAULTS | {"customized": False}


async def test_a_saved_policy_replaces_the_defaults_for_that_organization(
    client: httpx.AsyncClient,
    grants: GrantTable,
    admin: Caller,
    org_b: AccessRecords,
) -> None:
    body = DEFAULT_POLICY_BODY | {"max_age_days": 90, "mfa_required": True}
    response = await client.put(POLICY, headers=admin.headers, json=body)
    assert response.status_code == 200
    assert response.json() == body | {"customized": True}
    assert (await client.get(POLICY, headers=admin.headers)).json() == body | {"customized": True}

    grants.grant(admin.user_id, org_b.organization_id, "settings.view")
    elsewhere = Caller(admin.user_id, org_b.organization_id)
    other = await client.get(POLICY, headers=elsewhere.headers)
    assert other.json() == DEFAULTS | {"customized": False}

    again = await client.put(POLICY, headers=admin.headers, json=DEFAULTS)
    assert again.json() == DEFAULTS | {"customized": True}


async def test_changing_the_policy_needs_a_recent_sign_in(
    client: httpx.AsyncClient, admin: Caller
) -> None:
    headers = admin.headers | STALE_AUTHENTICATION
    response = await client.put(POLICY, headers=headers, json=DEFAULT_POLICY_BODY)
    assert error_code(response) == (403, "reauthentication_required")
    assert (await client.get(POLICY, headers=headers)).status_code == 200


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("min_length", 9),
        ("min_length", 129),
        ("history_count", 0),
        ("history_count", 25),
        ("lockout_threshold", 2),
        ("lockout_threshold", 11),
        ("lockout_minutes", 14),
        ("lockout_minutes", 1441),
        ("max_age_days", 29),
        ("max_age_days", 731),
    ],
)
async def test_each_rule_stays_within_its_limits(
    client: httpx.AsyncClient, admin: Caller, field: str, value: int
) -> None:
    body = DEFAULT_POLICY_BODY | {field: value}
    response = await client.put(POLICY, headers=admin.headers, json=body)
    assert error_code(response) == (422, "validation_error")
    assert field_errors(response) == {(field, "out_of_range")}


async def test_the_whole_policy_is_required(client: httpx.AsyncClient, admin: Caller) -> None:
    body = {key: value for key, value in DEFAULT_POLICY_BODY.items() if key != "mfa_required"}
    response = await client.put(POLICY, headers=admin.headers, json=body)
    assert field_errors(response) == {("mfa_required", "required")}


async def test_changes_are_audited(
    client: httpx.AsyncClient, db_session: AsyncSession, admin: Caller
) -> None:
    await client.put(POLICY, headers=admin.headers, json=DEFAULT_POLICY_BODY)
    stricter = DEFAULT_POLICY_BODY | {"min_length": 16}
    await client.put(POLICY, headers=admin.headers, json=stricter)
    statement = (
        select(AuditEvent.action, AuditEvent.changes)
        .where(AuditEvent.entity_type == "settings.password_policy")
        .order_by(AuditEvent.chain_seq)
    )
    events = [tuple(row) for row in await db_session.execute(statement)]
    assert [action for action, _ in events] == [
        "settings.password_policy.created",
        "settings.password_policy.updated",
    ]
    assert events[1][1] == {"before": {"min_length": 14}, "after": {"min_length": 16}}
