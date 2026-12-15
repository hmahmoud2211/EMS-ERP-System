"""`/feature-flags`: defaults, the deployment's and the organization's choices (D-074).

The client installs `employees`, whose `module.employees` flag is the only one registered here. A
switched-off module is observed through `GET /employees`, which answers `403 module_disabled`.
"""

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.access.tests.factories import AccessRecords
from app.modules.settings.models import FeatureFlag
from app.modules.settings.permissions import FEATURE_FLAGS_MANAGE, VIEW
from app.shared.models.audit import AuditEvent
from app.shared.services.scope import DataScope
from tests.support.access import Caller, GrantTable, caller_with
from tests.support.api import error_code

FLAGS = "/api/v1/feature-flags"
FLAG = f"{FLAGS}/module.employees"
DEFAULT = f"{FLAG}/deployment-default"
EMPLOYEES = "/api/v1/employees"


def reader_in(grants: GrantTable, records: AccessRecords) -> Caller:
    """A caller who can list employees, to observe whether the module is on."""
    return caller_with(grants, records.organization_id, "employees.view")


async def employees_status(client: httpx.AsyncClient, caller: Caller) -> int:
    return (await client.get(EMPLOYEES, headers=caller.headers)).status_code


async def test_every_flag_starts_at_its_default(client: httpx.AsyncClient, admin: Caller) -> None:
    response = await client.get(FLAGS, headers=admin.headers)
    assert response.status_code == 200
    assert response.json() == [
        {
            "key": "module.employees",
            "default": True,
            "deployment": None,
            "organization": None,
            "enabled": True,
        }
    ]


async def test_an_organizations_choice_applies_to_it_alone(
    client: httpx.AsyncClient,
    grants: GrantTable,
    admin: Caller,
    org_a: AccessRecords,
    org_b: AccessRecords,
) -> None:
    in_a, in_b = reader_in(grants, org_a), reader_in(grants, org_b)
    assert await employees_status(client, in_a) == 200  # Cached as on.

    response = await client.put(FLAG, headers=admin.headers, json={"enabled": False})
    assert response.status_code == 200
    assert response.json() == {
        "key": "module.employees",
        "default": True,
        "deployment": None,
        "organization": False,
        "enabled": False,
    }
    refused = await client.get(EMPLOYEES, headers=in_a.headers)
    assert error_code(refused) == (403, "module_disabled")
    assert await employees_status(client, in_b) == 200

    withdrawn = await client.put(FLAG, headers=admin.headers, json={"enabled": None})
    assert withdrawn.json()["organization"] is None
    assert withdrawn.json()["enabled"] is True
    assert await employees_status(client, in_a) == 200


async def test_the_deployments_choice_applies_where_no_organization_chose(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    grants: GrantTable,
    org_a: AccessRecords,
    org_b: AccessRecords,
) -> None:
    group = caller_with(grants, org_a.organization_id, FEATURE_FLAGS_MANAGE, scope=DataScope.ALL)
    in_a, in_b = reader_in(grants, org_a), reader_in(grants, org_b)
    b_admin = caller_with(grants, org_b.organization_id, FEATURE_FLAGS_MANAGE, VIEW)
    for caller in (in_a, in_b):
        assert await employees_status(client, caller) == 200  # Both cached as on.

    response = await client.put(DEFAULT, headers=group.headers, json={"enabled": False})
    assert response.status_code == 200
    assert response.json()["deployment"] is False
    for caller in (in_a, in_b):
        assert error_code(await client.get(EMPLOYEES, headers=caller.headers)) == (
            403,
            "module_disabled",
        )

    kept = await client.put(FLAG, headers=b_admin.headers, json={"enabled": True})
    assert kept.json() | {"key": None} == {
        "key": None,
        "default": True,
        "deployment": False,
        "organization": True,
        "enabled": True,
    }
    assert await employees_status(client, in_b) == 200
    assert await employees_status(client, in_a) == 403

    await client.put(DEFAULT, headers=group.headers, json={"enabled": None})
    assert await employees_status(client, in_a) == 200
    rows = await db_session.execute(select(FeatureFlag.organization_id, FeatureFlag.enabled))
    assert {tuple(row) for row in rows} == {(org_b.organization_id, True)}


async def test_the_deployments_choice_needs_a_group_wide_grant(
    client: httpx.AsyncClient, admin: Caller
) -> None:
    response = await client.put(DEFAULT, headers=admin.headers, json={"enabled": False})
    assert error_code(response) == (403, "settings.group_scope_required")


async def test_an_unknown_flag_is_not_found(
    client: httpx.AsyncClient, grants: GrantTable, admin: Caller, org_a: AccessRecords
) -> None:
    group = caller_with(grants, org_a.organization_id, FEATURE_FLAGS_MANAGE, scope=DataScope.ALL)
    for url, caller in (
        (f"{FLAGS}/auth.unknown", admin),
        (f"{FLAGS}/auth.unknown/deployment-default", group),
    ):
        response = await client.put(url, headers=caller.headers, json={"enabled": True})
        assert error_code(response) == (404, "not_found")
    malformed = await client.put(
        f"{FLAGS}/Not-A-Key", headers=admin.headers, json={"enabled": True}
    )
    assert error_code(malformed) == (400, "malformed_request")


async def test_choices_are_audited_in_the_organizations_chain(
    client: httpx.AsyncClient, db_session: AsyncSession, admin: Caller
) -> None:
    for enabled in (False, True, None):
        response = await client.put(FLAG, headers=admin.headers, json={"enabled": enabled})
        assert response.status_code == 200
    statement = (
        select(AuditEvent.action, AuditEvent.chain_id)
        .where(AuditEvent.entity_type == "settings.feature_flag")
        .order_by(AuditEvent.chain_seq)
    )
    events = [tuple(row) for row in await db_session.execute(statement)]
    assert [action for action, _ in events] == [
        "settings.feature_flag.created",
        "settings.feature_flag.updated",
        "settings.feature_flag.deleted",
    ]
    assert {chain for _, chain in events} == {admin.organization_id}
