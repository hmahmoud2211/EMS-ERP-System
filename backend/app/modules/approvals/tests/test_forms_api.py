"""Form administration over HTTP: definitions, drafts, sections, and publishing (D-090)."""

from typing import Any

import httpx
import pytest

from app.modules.access.tests.factories import AccessRecords
from app.modules.approvals import permissions
from app.modules.approvals.tests.requests import PURPOSE, form_schema
from app.modules.approvals.tests.support import Staff, caller
from tests.support.access import Caller, GrantTable
from tests.support.api import error_code, field_errors

FORMS = "/api/v1/form-definitions"
VERSIONS = "/api/v1/form-versions"
BODY = {"code": "synthetic_trip", "name_en": "Synthetic trip"}


@pytest.fixture
async def admin(grants: GrantTable, staff: Staff, org_a: AccessRecords) -> Caller:
    person = await staff.person()
    codes = (permissions.WORKFLOWS_VIEW, permissions.FORMS_MANAGE)
    return caller(grants, org_a.organization_id, person, *codes)


async def _created(client: httpx.AsyncClient, admin: Caller) -> tuple[str, str]:
    """A new form's id and its first draft's id."""
    response = await client.post(FORMS, headers=admin.headers, json=BODY)
    assert response.status_code == 201, response.text
    form_id = response.json()["id"]
    versions = await client.get(f"{FORMS}/{form_id}/versions", headers=admin.headers)
    (draft,) = versions.json()
    return form_id, draft["id"]


async def _put(
    client: httpx.AsyncClient, admin: Caller, version_id: str, schema: dict[str, Any]
) -> httpx.Response:
    return await client.put(f"{VERSIONS}/{version_id}/sections", headers=admin.headers, json=schema)


async def _publish(client: httpx.AsyncClient, admin: Caller, version_id: str) -> httpx.Response:
    return await client.post(f"{VERSIONS}/{version_id}/actions/publish", headers=admin.headers)


async def test_a_form_starts_with_an_empty_draft_that_cannot_be_published(
    client: httpx.AsyncClient, admin: Caller
) -> None:
    form_id, draft_id = await _created(client, admin)
    draft = (await client.get(f"{VERSIONS}/{draft_id}", headers=admin.headers)).json()
    assert (draft["version_no"], draft["status"], draft["sections"]) == (1, "draft", [])
    assert error_code(await _publish(client, admin, draft_id)) == (422, "approvals.version_empty")
    duplicate = await client.post(FORMS, headers=admin.headers, json=BODY)
    assert error_code(duplicate) == (409, "duplicate_record")
    listed = await client.get(FORMS, headers=admin.headers, params={"q": "trip"})
    assert [item["id"] for item in listed.json()["items"]] == [form_id]


async def test_a_form_needs_a_name(client: httpx.AsyncClient, admin: Caller) -> None:
    response = await client.post(FORMS, headers=admin.headers, json={"code": "nameless"})
    assert field_errors(response) == {("name_en", "required"), ("name_ar", "required")}


async def test_sections_are_checked_then_stored_and_published(
    client: httpx.AsyncClient, admin: Caller
) -> None:
    _, draft_id = await _created(client, admin)
    broken = form_schema(PURPOSE, PURPOSE | {"type": "number"})
    assert field_errors(await _put(client, admin, draft_id, broken)) == {
        ("sections.0.fields.1.key", "not_unique")
    }
    malformed = form_schema(PURPOSE | {"type": "password"})
    assert error_code(await _put(client, admin, draft_id, malformed)) == (422, "validation_error")
    urgent = {"key": "urgent", "type": "switch", "label_en": "Urgent"}
    shown = {"any": [{"field": "urgent", "op": "eq", "value": True}]}
    reason = PURPOSE | {"key": "reason", "visible_when": shown}
    stored = await _put(client, admin, draft_id, form_schema(PURPOSE, urgent, reason))
    assert stored.status_code == 200, stored.text
    field, _, conditional = stored.json()["sections"][0]["fields"]
    assert (field["key"], field["type"], field["required"]) == ("purpose", "text", True)
    assert conditional["visible_when"] == shown  # As stored: no empty keys.
    published = await _publish(client, admin, draft_id)
    assert published.status_code == 200, published.text
    assert published.json()["status"] == "published"
    assert published.json()["published_by_id"] == str(admin.user_id)
    refused = await _put(client, admin, draft_id, form_schema())
    assert error_code(refused) == (409, "approvals.version_not_draft")


async def test_a_new_draft_copies_the_published_version_and_replaces_it_once_published(
    client: httpx.AsyncClient, admin: Caller
) -> None:
    form_id, first_id = await _created(client, admin)
    await _put(client, admin, first_id, form_schema())
    await _publish(client, admin, first_id)
    created = await client.post(f"{FORMS}/{form_id}/versions", headers=admin.headers)
    assert created.status_code == 201, created.text
    second = created.json()
    assert (second["version_no"], second["status"]) == (2, "draft")
    assert second["sections"][0]["fields"][0]["key"] == "purpose"
    again = await client.post(f"{FORMS}/{form_id}/versions", headers=admin.headers)
    assert error_code(again) == (409, "approvals.draft_exists")
    await _publish(client, admin, second["id"])
    versions = (await client.get(f"{FORMS}/{form_id}/versions", headers=admin.headers)).json()
    assert {v["version_no"]: v["status"] for v in versions} == {1: "retired", 2: "published"}


async def test_renaming_and_deactivating_a_form_checks_its_version(
    client: httpx.AsyncClient, admin: Caller
) -> None:
    form_id, _ = await _created(client, admin)
    body = {"version": 1, "name_en": None, "name_ar": "رحلة تجريبية", "active": False}
    response = await client.patch(f"{FORMS}/{form_id}", headers=admin.headers, json=body)
    assert response.status_code == 200, response.text
    assert (response.json()["name_ar"], response.json()["active"]) == ("رحلة تجريبية", False)
    assert response.json()["version"] == 2
    stale = await client.patch(f"{FORMS}/{form_id}", headers=admin.headers, json=body)
    assert error_code(stale) == (409, "version_conflict")
    nameless = {"version": 2, "name_ar": None}
    response = await client.patch(f"{FORMS}/{form_id}", headers=admin.headers, json=nameless)
    assert field_errors(response) == {("name_en", "required"), ("name_ar", "required")}
