"""Business locations: their position, their branch, and whom a narrow grant shows them to."""

import uuid
from typing import Any

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.organizations.models import BusinessLocation
from app.modules.organizations.permissions import VIEW
from app.modules.organizations.tests.factories import OrgRecords, StructureFactories
from app.shared.services.scope import DataScope, Reach
from tests.support.access import Caller, GrantTable
from tests.support.api import error_code, field_errors

URL = "/api/v1/business-locations"
BRANCHES = "/api/v1/branches"
PLANT = {
    "code": "plant-1",
    "name_en": "Synthetic plant",
    "latitude": "30.044420",
    "longitude": "-31.2357",
    "radius_meters": 250,
}


async def _create(client: httpx.AsyncClient, caller: Caller, **body: Any) -> httpx.Response:
    return await client.post(URL, headers=caller.headers, json=PLANT | body)


async def _patch(
    client: httpx.AsyncClient, caller: Caller, url: str, **changes: Any
) -> httpx.Response:
    version = (await client.get(url, headers=caller.headers)).json()["version"]
    return await client.patch(url, headers=caller.headers, json={"version": version} | changes)


async def _action(
    client: httpx.AsyncClient, caller: Caller, url: str, action: str
) -> httpx.Response:
    version = (await client.get(url, headers=caller.headers)).json()["version"]
    return await client.post(
        f"{url}/actions/{action}", headers=caller.headers, json={"version": version}
    )


async def test_creates_a_location_with_its_position(
    client: httpx.AsyncClient, admin: Caller, org_a: OrgRecords
) -> None:
    """The coordinates are decimal strings, as exact as they were sent."""
    created = await _create(client, admin, branch_id=str(org_a.branch_id), address_line="Km 12")
    assert created.status_code == 201
    body = created.json()
    assert created.headers["Location"].endswith(f"{URL}/{body['id']}")
    assert (body["code"], body["status"], body["version"]) == ("PLANT-1", "active", 1)
    assert (body["latitude"], body["longitude"]) == ("30.044420", "-31.235700")
    assert (body["radius_meters"], body["address_line"]) == (250, "Km 12")
    assert body["branch"]["id"] == str(org_a.branch_id)
    read = await client.get(f"{URL}/{body['id']}", headers=admin.headers)
    assert read.json() == body


async def test_a_location_may_have_no_position_and_no_branch(
    client: httpx.AsyncClient, admin: Caller
) -> None:
    body = {"code": "SITE", "name_ar": "موقع تجريبي"}
    created = (await client.post(URL, headers=admin.headers, json=body)).json()
    nothing = ("branch", "address_line", "latitude", "longitude", "radius_meters", "name_en")
    assert {created[name] for name in nothing} == {None}


async def test_the_position_is_whole_or_not_there(client: httpx.AsyncClient, admin: Caller) -> None:
    for missing in ({"radius_meters"}, {"latitude"}, {"latitude", "longitude"}):
        refused = await _create(client, admin, **dict.fromkeys(missing))
        assert refused.status_code == 422
        assert field_errors(refused) == {(name, "required") for name in missing}

    url = f"{URL}/{(await _create(client, admin)).json()['id']}"
    refused = await _patch(client, admin, url, longitude=None)
    assert field_errors(refused) == {("longitude", "required")}
    cleared = await _patch(client, admin, url, latitude=None, longitude=None, radius_meters=None)
    assert cleared.json()["latitude"] is None
    refused = await _patch(client, admin, url, radius_meters=100)
    assert field_errors(refused) == {("latitude", "required"), ("longitude", "required")}


@pytest.mark.parametrize(
    ("values", "code"),
    [
        ({"latitude": "90.000001"}, "out_of_range"),
        ({"latitude": "-90.5"}, "out_of_range"),
        ({"longitude": "180.000001"}, "out_of_range"),
        ({"radius_meters": 19}, "out_of_range"),
        ({"radius_meters": 5001}, "out_of_range"),
    ],
)
async def test_a_position_is_on_the_map(
    client: httpx.AsyncClient, admin: Caller, values: dict[str, Any], code: str
) -> None:
    refused = await _create(client, admin, **values)
    assert refused.status_code == 422
    assert field_errors(refused) == {(name, code) for name in values}


async def test_a_position_has_six_decimals_at_most(
    client: httpx.AsyncClient, admin: Caller
) -> None:
    """What is more exact than that isn't rounded without saying so."""
    refused = await _create(client, admin, latitude="30.0444201")
    assert refused.status_code == 422
    assert {field for field, _ in field_errors(refused)} == {"latitude"}


async def test_needs_a_name_and_a_code_of_its_own(client: httpx.AsyncClient, admin: Caller) -> None:
    unnamed = await _create(client, admin, name_en=None)
    assert field_errors(unnamed) == {("name_en", "required"), ("name_ar", "required")}
    assert (await _create(client, admin)).status_code == 201
    taken = await _create(client, admin)
    assert (taken.status_code, field_errors(taken)) == (409, {("code", "not_unique")})


async def test_the_branch_must_be_active(
    client: httpx.AsyncClient,
    admin: Caller,
    db_session: AsyncSession,
    factories: StructureFactories,
    org_a: OrgRecords,
) -> None:
    """When it is chosen, and to activate the location again."""
    organization_id = org_a.organization_id
    branch = await factories.branches.create(
        db_session, organization_id=organization_id, status="inactive"
    )
    closed_id = branch.id
    there = await factories.locations.create(
        db_session, organization_id=organization_id, branch_id=closed_id, status="inactive"
    )
    there_id = there.id
    await db_session.commit()
    refused = await _create(client, admin, branch_id=str(closed_id))
    assert field_errors(refused) == {("branch_id", "inactive_reference")}
    url = f"{URL}/{org_a.business_location_id}"
    refused = await _patch(client, admin, url, branch_id=str(closed_id))
    assert field_errors(refused) == {("branch_id", "inactive_reference")}

    url = f"{URL}/{there_id}"
    blocked = await _action(client, admin, url, "activate")
    assert error_code(blocked) == (409, "organizations.parent_inactive")
    moved = await _patch(client, admin, url, branch_id=None)
    assert moved.json()["branch"] is None
    assert (await _action(client, admin, url, "activate")).json()["status"] == "active"


async def test_a_branch_stays_active_while_it_has_active_locations(
    client: httpx.AsyncClient, admin: Caller, db_session: AsyncSession, org_a: OrgRecords
) -> None:
    branch = (
        await client.post(BRANCHES, headers=admin.headers, json={"code": "B2", "name_en": "Two"})
    ).json()["id"]
    location = (await _create(client, admin, branch_id=branch)).json()["id"]
    blocked = await _action(client, admin, f"{BRANCHES}/{branch}", "deactivate")
    assert error_code(blocked) == (409, "organizations.active_dependents")
    assert (await _action(client, admin, f"{URL}/{location}", "deactivate")).is_success
    assert (await _action(client, admin, f"{BRANCHES}/{branch}", "deactivate")).is_success
    record = await db_session.get_one(BusinessLocation, uuid.UUID(location))
    assert record.status == "inactive"


async def test_a_narrow_grant_shows_the_locations_of_its_branches_and_of_none(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    factories: StructureFactories,
    grants: GrantTable,
    org_a: OrgRecords,
) -> None:
    organization_id = org_a.organization_id
    other = await factories.branches.create(db_session, organization_id=organization_id)
    here, there = [
        (
            await factories.locations.create(
                db_session, organization_id=organization_id, branch_id=branch_id
            )
        ).id
        for branch_id in (org_a.branch_id, other.id)
    ]
    await db_session.commit()
    caller = Caller(uuid.uuid7(), organization_id)
    reach = Reach(branch_ids=frozenset({org_a.branch_id}))
    grants.grant(caller.user_id, organization_id, VIEW, scope=DataScope.BRANCH, reach=reach)

    listed = await client.get(URL, headers=caller.headers)
    ids = {item["id"] for item in listed.json()["items"]}
    assert ids == {str(here), str(org_a.business_location_id)}
    assert (await client.get(f"{URL}/{here}", headers=caller.headers)).status_code == 200
    hidden = await client.get(f"{URL}/{there}", headers=caller.headers)
    assert error_code(hidden) == (404, "not_found")


async def test_filters_and_searches(
    client: httpx.AsyncClient, admin: Caller, org_a: OrgRecords
) -> None:
    of_branch = await _create(
        client, admin, branch_id=str(org_a.branch_id), address_line="Canal Road"
    )
    of_branch_id = of_branch.json()["id"]

    async def ids(**params: str) -> set[str]:
        response = await client.get(URL, headers=admin.headers, params=params)
        assert response.status_code == 200, response.text
        return {item["id"] for item in response.json()["items"]}

    assert await ids(branch_id=str(org_a.branch_id)) == {of_branch_id}
    assert await ids(branch_id__isnull="true") == {str(org_a.business_location_id)}
    assert await ids(q="canal") == {of_branch_id}
    assert await ids(status="inactive") == set()
