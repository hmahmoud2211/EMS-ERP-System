"""The lists that an organization sets up for its CRM (D-121, D-122). They all work alike."""

import uuid

import httpx
import pytest

from app.modules.crm.models import CatalogEntry, CustomerSegment, LeadSource, LostReason
from app.modules.crm.tests.support import (
    LOST_REASONS,
    SEGMENTS,
    SOURCES,
    SalesOffice,
    listed,
)
from tests.support.access import Caller
from tests.support.api import error_code, field_errors

LISTS: list[tuple[str, type[CatalogEntry]]] = [
    (SEGMENTS, CustomerSegment),
    (SOURCES, LeadSource),
    (LOST_REASONS, LostReason),
]
each_list = pytest.mark.parametrize(("url", "model"), LISTS)


@each_list
async def test_adds_an_entry_and_changes_it(
    client: httpx.AsyncClient, manager: Caller, url: str, model: type[CatalogEntry]
) -> None:
    names = {"name_en": "Factories", "name_ar": "مصانع"}
    response = await client.post(url, json=names, headers=manager.headers)
    assert response.status_code == 201, response.text
    body = response.json()
    assert (body["name_en"], body["name_ar"], body["active"]) == ("Factories", "مصانع", True)
    changes = {"version": 1, "name_en": None, "active": False}
    item = f"{url}/{body['id']}"
    changed = await client.patch(item, json=changes, headers=manager.headers)
    assert (changed.json()["name_en"], changed.json()["active"]) == (None, False)
    stale = await client.patch(item, json=changes, headers=manager.headers)
    assert error_code(stale) == (409, "version_conflict")


@each_list
async def test_an_entry_has_a_name_of_its_own(
    client: httpx.AsyncClient,
    office: SalesOffice,
    elsewhere: SalesOffice,
    manager: Caller,
    url: str,
    model: type[CatalogEntry],
) -> None:
    await office.entry(model, name_en="Factories", name_ar="مصانع")
    await elsewhere.entry(model, name_en="Utilities")
    for field, value in (("name_en", "Factories"), ("name_ar", "مصانع")):
        taken = await client.post(url, json={field: value}, headers=manager.headers)
        assert error_code(taken) == (409, "duplicate_record")
        assert field_errors(taken) == {(field, "not_unique")}
    nameless = await client.post(url, json={}, headers=manager.headers)
    assert field_errors(nameless) == {("name_en", "required"), ("name_ar", "required")}
    free = await client.post(url, json={"name_en": "Utilities"}, headers=manager.headers)
    assert free.status_code == 201


@each_list
async def test_lists_them_by_name_and_those_in_use(
    client: httpx.AsyncClient,
    office: SalesOffice,
    reader: Caller,
    url: str,
    model: type[CatalogEntry],
) -> None:
    second: uuid.UUID = await office.entry(model, name_en="Beta")
    first = await office.entry(model, name_en="Alpha", active=False)
    assert await listed(client, reader, url) == [first, second]
    assert await listed(client, reader, url, active="true") == [second]
    assert await listed(client, reader, url, q="alp") == [first]
