"""Branches: codes, the headquarters rule, defaults, deactivation, and deletion."""

import httpx

from app.modules.organizations.tests.factories import OrgRecords
from app.modules.organizations.tests.helpers import error_code, field_errors
from tests.support.access import Caller

URL = "/api/v1/branches"


async def _create(client: httpx.AsyncClient, caller: Caller, **body: object) -> httpx.Response:
    return await client.post(URL, headers=caller.headers, json={"name_en": "Synthetic"} | body)


async def test_creates_a_branch_with_the_organization_country(
    client: httpx.AsyncClient, admin: Caller
) -> None:
    response = await _create(client, admin, code=" alex-01 ", name_ar="فرع تجريبي")
    assert response.status_code == 201
    branch = response.json()
    assert response.headers["Location"] == f"{URL}/{branch['id']}"
    assert (branch["code"], branch["country_code"]) == ("ALEX-01", "EG")
    assert (branch["is_headquarters"], branch["status"], branch["version"]) == (False, "active", 1)

    abroad = await _create(client, admin, code="RUH", country_code="sa")
    assert abroad.json()["country_code"] == "SA"


async def test_codes_are_unique_within_an_organization_only(
    client: httpx.AsyncClient, admin: Caller, admin_b: Caller
) -> None:
    assert (await _create(client, admin, code="SHARED")).status_code == 201
    duplicate = await _create(client, admin, code="shared")
    assert error_code(duplicate) == (409, "duplicate_record")
    assert field_errors(duplicate) == {("code", "not_unique")}
    assert (await _create(client, admin_b, code="SHARED")).status_code == 201


async def test_an_organization_has_one_headquarters(
    client: httpx.AsyncClient, admin: Caller, admin_b: Caller
) -> None:
    assert (await _create(client, admin, code="HQ", is_headquarters=True)).status_code == 201
    second = await _create(client, admin, code="HQ2", is_headquarters=True)
    assert error_code(second) == (409, "duplicate_record")
    assert field_errors(second) == {("is_headquarters", "not_unique")}
    other = await _create(client, admin_b, code="HQ", is_headquarters=True)
    assert other.status_code == 201


async def test_rejects_an_unknown_country(client: httpx.AsyncClient, admin: Caller) -> None:
    response = await _create(client, admin, code="NOWHERE", country_code="ZZ")
    assert field_errors(response) == {("country_code", "invalid_reference")}


async def test_updates_and_clears_fields(
    client: httpx.AsyncClient, admin: Caller, org_a: OrgRecords
) -> None:
    url = f"{URL}/{org_a.branch_id}"
    body = {"version": 1, "email": "branch@example.test", "phone": "+20 2 0000 0000"}
    first = await client.patch(url, headers=admin.headers, json=body)
    assert (first.status_code, first.json()["email"], first.json()["version"]) == (
        200,
        "branch@example.test",
        2,
    )
    cleared = await client.patch(url, headers=admin.headers, json={"version": 2, "email": None})
    assert cleared.json()["email"] is None
    assert cleared.json()["phone"] == "+20 2 0000 0000"  # Omitted fields are unchanged.

    refused = await client.patch(url, headers=admin.headers, json={"version": 3, "code": None})
    assert field_errors(refused) == {("code", "required")}


async def test_filters_and_searches(client: httpx.AsyncClient, admin: Caller) -> None:
    await _create(client, admin, code="HQ", name_en="Synthetic Head Office", is_headquarters=True)
    headquarters = await client.get(URL, headers=admin.headers, params={"is_headquarters": "true"})
    assert [item["code"] for item in headquarters.json()["items"]] == ["HQ"]
    found = await client.get(URL, headers=admin.headers, params={"q": "head off"})
    assert [item["code"] for item in found.json()["items"]] == ["HQ"]


async def test_a_branch_with_active_departments_stays_active(
    client: httpx.AsyncClient, admin: Caller, org_a: OrgRecords
) -> None:
    url = f"{URL}/{org_a.branch_id}/actions/deactivate"
    blocked = await client.post(url, headers=admin.headers, json={"version": 1})
    assert error_code(blocked) == (409, "organizations.active_dependents")


async def test_deactivates_and_reactivates(client: httpx.AsyncClient, admin: Caller) -> None:
    created = (await _create(client, admin, code="SPARE")).json()
    url = f"{URL}/{created['id']}/actions"
    inactive = await client.post(f"{url}/deactivate", headers=admin.headers, json={"version": 1})
    assert (inactive.json()["status"], inactive.json()["version"]) == ("inactive", 2)
    stale = await client.post(f"{url}/activate", headers=admin.headers, json={"version": 1})
    assert error_code(stale) == (409, "version_conflict")
    active = await client.post(f"{url}/activate", headers=admin.headers, json={"version": 2})
    assert active.json()["status"] == "active"

    listed = await client.get(URL, headers=admin.headers, params={"status": "inactive"})
    assert listed.json()["items"] == []


async def test_deletes_only_an_unreferenced_branch(
    client: httpx.AsyncClient, admin: Caller, org_a: OrgRecords
) -> None:
    in_use = await client.delete(f"{URL}/{org_a.branch_id}", headers=admin.headers)
    assert error_code(in_use) == (409, "record_in_use")

    spare = (await _create(client, admin, code="SPARE")).json()
    deleted = await client.delete(f"{URL}/{spare['id']}", headers=admin.headers)
    assert deleted.status_code == 204
    gone = await client.get(f"{URL}/{spare['id']}", headers=admin.headers)
    assert error_code(gone) == (404, "not_found")
    still_there = await client.get(f"{URL}/{org_a.branch_id}", headers=admin.headers)
    assert still_there.status_code == 200
