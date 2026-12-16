"""Employment types: the organization's own list (Rule §4, D-100), through the shared
`CatalogService`."""

import uuid
from typing import Any

import httpx
import pytest

from app.modules.employees.tests.endpoints import TYPES
from app.modules.employees.tests.profiles import ProfileRecords
from tests.support.access import Caller
from tests.support.api import error_code, field_errors


async def _add(client: httpx.AsyncClient, caller: Caller, **values: Any) -> httpx.Response:
    body = {"code": "fixed", "name_en": "Synthetic fixed term"} | values
    return await client.post(TYPES, headers=caller.headers, json=body)


async def test_adds_one_and_reads_it_back(client: httpx.AsyncClient, hr: Caller) -> None:
    added = await _add(client, hr, name_ar="محدد المدة", requires_end_date=True)
    assert added.status_code == 201, added.text
    record = added.json()
    assert (record["code"], record["status"], record["version"]) == ("FIXED", "active", 1)
    assert record["requires_end_date"] is True
    assert added.headers["Location"] == f"{TYPES}/{record['id']}"

    read = await client.get(f"{TYPES}/{record['id']}", headers=hr.headers)
    assert read.json() == record


async def test_codes_are_unique_in_the_organization(
    client: httpx.AsyncClient, hr: Caller, hr_b: Caller
) -> None:
    first = (await _add(client, hr)).json()
    again = await _add(client, hr, code="Fixed")
    assert error_code(again) == (409, "duplicate_record")
    assert field_errors(again) == {("code", "not_unique")}
    assert (await _add(client, hr_b)).status_code == 201

    other = (await _add(client, hr, code="other")).json()
    renamed = await client.patch(
        f"{TYPES}/{other['id']}", headers=hr.headers, json={"version": 1, "code": first["code"]}
    )
    assert field_errors(renamed) == {("code", "not_unique")}


async def test_one_name_is_enough_and_the_last_one_stays(
    client: httpx.AsyncClient, hr: Caller
) -> None:
    nameless = await _add(client, hr, name_en=None)
    assert field_errors(nameless) == {("name_en", "required"), ("name_ar", "required")}

    record = (await _add(client, hr)).json()
    url = f"{TYPES}/{record['id']}"
    cleared = await client.patch(url, headers=hr.headers, json={"version": 1, "name_en": None})
    assert field_errors(cleared) == {("name_en", "required"), ("name_ar", "required")}
    changes = {"version": 1, "name_en": None, "name_ar": "محدد المدة"}
    replaced = await client.patch(url, headers=hr.headers, json=changes)
    assert (replaced.json()["name_en"], replaced.json()["version"]) == (None, 2)


async def test_changes_need_the_current_version(
    client: httpx.AsyncClient, hr: Caller, profile_a: ProfileRecords
) -> None:
    url = f"{TYPES}/{profile_a.employment_type_id}"
    stale = {"version": 7}
    for response in (
        await client.patch(url, headers=hr.headers, json=stale | {"name_en": "Synthetic"}),
        await client.post(f"{url}/actions/deactivate", headers=hr.headers, json=stale),
    ):
        assert error_code(response) == (409, "version_conflict")


async def test_one_in_use_is_deactivated_instead_of_deleted(
    client: httpx.AsyncClient, hr: Caller, profile_a: ProfileRecords
) -> None:
    url = f"{TYPES}/{profile_a.employment_type_id}"
    assert error_code(await client.delete(url, headers=hr.headers)) == (409, "record_in_use")

    off = await client.post(f"{url}/actions/deactivate", headers=hr.headers, json={"version": 1})
    assert (off.json()["status"], off.json()["version"]) == ("inactive", 2)
    again = await client.post(f"{url}/actions/deactivate", headers=hr.headers, json={"version": 2})
    assert error_code(again) == (409, "invalid_state_transition")
    on = await client.post(f"{url}/actions/activate", headers=hr.headers, json={"version": 2})
    assert on.json()["status"] == "active"


@pytest.mark.parametrize(
    ("query", "codes"),
    [
        ({"status": "active"}, ["FIXED", "INTERN"]),
        ({"status": "inactive"}, ["OLD"]),
        ({"q": "fixed"}, ["FIXED"]),
        ({"sort": "-code"}, ["OLD", "INTERN", "FIXED"]),
    ],
)
async def test_the_list_filters_searches_and_sorts(
    client: httpx.AsyncClient,
    hr: Caller,
    profile_a: ProfileRecords,
    query: dict[str, str],
    codes: list[str],
) -> None:
    for code, name in (("fixed", "Fixed term"), ("intern", "Internship"), ("old", "Former")):
        record = (await _add(client, hr, code=code, name_en=f"Synthetic {name}")).json()
    url = f"{TYPES}/{record['id']}/actions/deactivate"
    await client.post(url, headers=hr.headers, json={"version": 1})

    listed = await client.get(TYPES, headers=hr.headers, params=query)
    fixture = str(profile_a.employment_type_id)
    found = [item["code"] for item in listed.json()["items"] if item["id"] != fixture]
    assert found == codes


async def test_an_unknown_one_is_not_found(client: httpx.AsyncClient, hr: Caller) -> None:
    url = f"{TYPES}/{uuid.uuid7()}"
    assert error_code(await client.get(url, headers=hr.headers)) == (404, "not_found")
