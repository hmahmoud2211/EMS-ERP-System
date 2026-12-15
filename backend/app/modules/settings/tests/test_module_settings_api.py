"""`/module-settings`: switching optional modules off per organization (D-074)."""

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.redis import create_redis
from app.modules.access.tests.factories import AccessRecords
from app.modules.settings.models import ModuleSetting
from app.modules.settings.services.configuration import CACHE_SECONDS
from app.modules.settings.tests.test_feature_flags_api import EMPLOYEES, reader_in
from tests.support.access import Caller, GrantTable
from tests.support.api import error_code

MODULES = "/api/v1/module-settings"


def setting(module_id: str, *, switchable: bool = False, enabled: bool = True) -> dict[str, object]:
    return {
        "module_id": module_id,
        "switchable": switchable,
        "flag_enabled": True,
        "switched_off": not enabled,
        "enabled": enabled,
    }


async def test_every_installed_module_is_listed(client: httpx.AsyncClient, admin: Caller) -> None:
    response = await client.get(MODULES, headers=admin.headers)
    assert response.status_code == 200
    assert response.json() == [
        setting("access"),
        setting("employees", switchable=True),
        setting("organizations"),
        setting("settings"),
        setting("users"),
    ]


async def test_a_module_switched_off_is_refused_in_that_organization_only(
    client: httpx.AsyncClient,
    grants: GrantTable,
    admin: Caller,
    org_a: AccessRecords,
    org_b: AccessRecords,
) -> None:
    in_a, in_b = reader_in(grants, org_a), reader_in(grants, org_b)
    assert (await client.get(EMPLOYEES, headers=in_a.headers)).status_code == 200

    off = await client.put(f"{MODULES}/employees", headers=admin.headers, json={"enabled": False})
    assert off.status_code == 200
    assert off.json() == setting("employees", switchable=True, enabled=False)
    refused = await client.get(EMPLOYEES, headers=in_a.headers)
    assert error_code(refused) == (403, "module_disabled")
    assert (await client.get(EMPLOYEES, headers=in_b.headers)).status_code == 200

    on = await client.put(f"{MODULES}/employees", headers=admin.headers, json={"enabled": True})
    assert on.json() == setting("employees", switchable=True)
    assert (await client.get(EMPLOYEES, headers=in_a.headers)).status_code == 200


async def test_platform_modules_cannot_be_switched_off(
    client: httpx.AsyncClient, admin: Caller
) -> None:
    for module_id in ("users", "settings", "access"):
        response = await client.put(
            f"{MODULES}/{module_id}", headers=admin.headers, json={"enabled": False}
        )
        assert error_code(response) == (422, "settings.module_not_switchable")


async def test_an_uninstalled_module_is_not_found(client: httpx.AsyncClient, admin: Caller) -> None:
    for module_id in ("crm", "auth"):
        response = await client.put(
            f"{MODULES}/{module_id}", headers=admin.headers, json={"enabled": False}
        )
        assert error_code(response) == (404, "not_found")


async def test_a_change_clears_the_cached_configuration(
    client: httpx.AsyncClient,
    settings: Settings,
    grants: GrantTable,
    admin: Caller,
    org_a: AccessRecords,
) -> None:
    """The first check caches the organization's configuration; the switch forgets it."""
    key = f"{settings.rate_limit_namespace}:settings:configuration:{org_a.organization_id}"
    redis = create_redis(settings)
    try:
        await client.get(EMPLOYEES, headers=reader_in(grants, org_a).headers)
        assert 0 < await redis.ttl(key) <= CACHE_SECONDS
        await client.put(f"{MODULES}/employees", headers=admin.headers, json={"enabled": False})
        assert await redis.exists(key) == 0
    finally:
        await redis.aclose()


async def test_checks_are_answered_from_the_cache_until_it_is_cleared(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    settings: Settings,
    grants: GrantTable,
    org_a: AccessRecords,
) -> None:
    """A change made behind the service's back isn't seen until the cached value goes."""
    in_a = reader_in(grants, org_a)
    assert (await client.get(EMPLOYEES, headers=in_a.headers)).status_code == 200
    off = ModuleSetting(organization_id=org_a.organization_id, module_id="employees", enabled=False)
    db_session.add(off)
    await db_session.commit()
    assert (await client.get(EMPLOYEES, headers=in_a.headers)).status_code == 200

    key = f"{settings.rate_limit_namespace}:settings:configuration:{org_a.organization_id}"
    redis = create_redis(settings)
    try:
        await redis.delete(key)
    finally:
        await redis.aclose()
    refused = await client.get(EMPLOYEES, headers=in_a.headers)
    assert error_code(refused) == (403, "module_disabled")
