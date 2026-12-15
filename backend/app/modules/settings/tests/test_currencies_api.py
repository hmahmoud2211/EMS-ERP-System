"""`/currencies`: the list anyone signed in reads, and switching one on or off (D-095)."""

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.access.tests.factories import AccessRecords
from app.modules.settings.permissions import CURRENCIES_MANAGE
from app.modules.settings.tests.test_bootstrap_api import as_user
from app.shared.models.audit import AuditEvent
from app.shared.services.scope import DataScope
from tests.support.access import Caller, GrantTable, caller_with
from tests.support.api import error_code

CURRENCIES = "/api/v1/currencies"
FIRST = ["EGP", "EUR", "OMR", "SAR", "USD"]


@pytest.fixture
def manager(grants: GrantTable, org_a: AccessRecords) -> Caller:
    return caller_with(grants, org_a.organization_id, CURRENCIES_MANAGE, scope=DataScope.ALL)


async def _codes(client: httpx.AsyncClient, caller: Caller, query: str = "") -> list[str]:
    response = await client.get(f"{CURRENCIES}{query}", headers=as_user(caller.user_id))
    assert response.status_code == 200, response.text
    return [each["code"] for each in response.json()["items"]]


async def _switch(
    client: httpx.AsyncClient, caller: Caller, code: str, action: str
) -> httpx.Response:
    return await client.post(f"{CURRENCIES}/{code}/actions/{action}", headers=caller.headers)


async def test_lists_every_currency_by_code(client: httpx.AsyncClient, manager: Caller) -> None:
    codes = await _codes(client, manager)
    assert codes == sorted(codes)
    assert len(codes) == 153
    assert await _codes(client, manager, "?is_active=true") == FIRST
    assert await _codes(client, manager, "?is_active=false") == [c for c in codes if c not in FIRST]


async def test_amounts_have_the_decimals_of_iso_4217(
    client: httpx.AsyncClient, manager: Caller
) -> None:
    """Not those of everyday prices, which drop the fils and the cents people stopped using."""
    response = await client.get(CURRENCIES, headers=as_user(manager.user_id))
    units = {each["code"]: each["minor_units"] for each in response.json()["items"]}
    assert (units["EGP"], units["OMR"], units["JPY"], units["IQD"], units["LBP"]) == (2, 3, 0, 3, 2)


async def test_needs_a_signed_in_user(client: httpx.AsyncClient) -> None:
    assert error_code(await client.get(CURRENCIES)) == (401, "authentication_required")


async def test_switches_a_currency_on_and_off(
    client: httpx.AsyncClient, db_session: AsyncSession, manager: Caller
) -> None:
    response = await _switch(client, manager, "AED", "activate")
    assert response.status_code == 200, response.text
    assert response.json() == {
        "code": "AED",
        "name_en": "United Arab Emirates Dirham",
        "name_ar": "درهم إماراتي",
        "symbol": "AED",
        "minor_units": 2,
        "is_active": True,
    }
    assert "AED" in await _codes(client, manager, "?is_active=true")

    assert (await _switch(client, manager, "AED", "deactivate")).json()["is_active"] is False
    assert "AED" not in await _codes(client, manager, "?is_active=true")

    events = select(AuditEvent).where(AuditEvent.action.like("settings.currency.%"))
    recorded = {each.action: each for each in (await db_session.execute(events)).scalars()}
    assert set(recorded) == {"settings.currency.activated", "settings.currency.deactivated"}
    activated = recorded["settings.currency.activated"]
    assert (activated.details, activated.organization_id) == ({"code": "AED"}, None)
    assert activated.actor_user_id == manager.user_id


@pytest.mark.parametrize(("code", "action"), [("USD", "activate"), ("AED", "deactivate")])
async def test_only_a_change_is_accepted(
    client: httpx.AsyncClient, manager: Caller, code: str, action: str
) -> None:
    response = await _switch(client, manager, code, action)
    assert error_code(response) == (409, "invalid_state_transition")


async def test_keeps_a_currency_that_an_organization_keeps_its_accounts_in(
    client: httpx.AsyncClient, manager: Caller
) -> None:
    response = await _switch(client, manager, "EGP", "deactivate")
    assert error_code(response) == (409, "settings.base_currency")


async def test_an_unknown_currency(client: httpx.AsyncClient, manager: Caller) -> None:
    assert error_code(await _switch(client, manager, "XXX", "activate")) == (404, "not_found")
    assert error_code(await _switch(client, manager, "aed", "activate"))[0] == 400


async def test_a_grant_in_one_organization_is_not_enough(
    client: httpx.AsyncClient, grants: GrantTable, org_a: AccessRecords
) -> None:
    caller = caller_with(grants, org_a.organization_id, CURRENCIES_MANAGE)
    response = await _switch(client, caller, "AED", "activate")
    assert error_code(response) == (403, "permission_denied")
