"""`/branding`: the organization's brand colours (DESIGN_SYSTEM §6, D-074)."""

import httpx
import pytest

from app.modules.access.tests.factories import AccessRecords
from tests.support.access import Caller, GrantTable
from tests.support.api import error_code, field_errors

BRANDING = "/api/v1/branding"
NONE = {"primary_color": None, "secondary_color": None}


async def test_the_apps_colours_apply_until_the_organization_sets_its_own(
    client: httpx.AsyncClient, admin: Caller
) -> None:
    response = await client.get(BRANDING, headers=admin.headers)
    assert response.status_code == 200
    assert response.json() == NONE


async def test_colours_are_stored_in_upper_case_for_the_organization_only(
    client: httpx.AsyncClient, grants: GrantTable, admin: Caller, org_b: AccessRecords
) -> None:
    body = {"primary_color": " #0b5fff ", "secondary_color": "#00A86B"}
    response = await client.put(BRANDING, headers=admin.headers, json=body)
    assert response.status_code == 200
    expected = {"primary_color": "#0B5FFF", "secondary_color": "#00A86B"}
    assert response.json() == expected
    assert (await client.get(BRANDING, headers=admin.headers)).json() == expected

    grants.grant(admin.user_id, org_b.organization_id, "settings.view")
    other = await client.get(BRANDING, headers=Caller(admin.user_id, org_b.organization_id).headers)
    assert other.json() == NONE

    cleared = await client.put(
        BRANDING, headers=admin.headers, json={"primary_color": None, "secondary_color": "#00A86B"}
    )
    assert cleared.json() == {"primary_color": None, "secondary_color": "#00A86B"}


@pytest.mark.parametrize("color", ["#0B5FF", "0B5FFF", "#0B5FFG", "#0B5FFF00", "blue", ""])
async def test_a_colour_is_six_hex_digits(
    client: httpx.AsyncClient, admin: Caller, color: str
) -> None:
    response = await client.put(
        BRANDING, headers=admin.headers, json={"primary_color": color, "secondary_color": None}
    )
    assert error_code(response) == (422, "validation_error")
    assert field_errors(response) == {("primary_color", "invalid_format")}
