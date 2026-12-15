"""Document categories and retention policies (D-092)."""

from datetime import UTC, datetime
from typing import Any

import httpx
import pytest

from app.modules.documents.permissions import RETENTION_MANAGE, VIEW
from app.modules.documents.tests.support import Library
from tests.support.access import Caller
from tests.support.api import error_code, field_errors

CATEGORIES = "/api/v1/document-categories"
POLICIES = "/api/v1/retention-policies"
POLICY = {"code": "five_years", "name_en": "Five years", "retain_days": 1826, "action": "archive"}


@pytest.fixture
async def manager(library: Library) -> Caller:
    return library.caller(await library.person(), VIEW, RETENTION_MANAGE)


async def test_creates_a_policy_and_a_category_under_it(
    client: httpx.AsyncClient, manager: Caller
) -> None:
    policy = await client.post(POLICIES, headers=manager.headers, json=POLICY)
    assert policy.status_code == 201, policy.text
    assert policy.json() | POLICY == policy.json()
    assert policy.json()["active"] is True
    body = {"code": "contracts", "name_ar": "عقود", "retention_policy_id": policy.json()["id"]}
    category = await client.post(CATEGORIES, headers=manager.headers, json=body)
    assert category.status_code == 201, category.text
    assert category.json() | body == category.json()


@pytest.mark.parametrize("path", [CATEGORIES, POLICIES])
async def test_needs_a_name_and_a_free_code(
    client: httpx.AsyncClient, manager: Caller, path: str
) -> None:
    body = {"code": "contracts"} | (
        {"retain_days": 30, "action": "review"} if path == POLICIES else {}
    )
    unnamed = await client.post(path, headers=manager.headers, json=body)
    assert field_errors(unnamed) == {("name_en", "required"), ("name_ar", "required")}
    named = body | {"name_en": "Contracts"}
    created = await client.post(path, headers=manager.headers, json=named)
    assert created.status_code == 201, created.text
    again = await client.post(path, headers=manager.headers, json=named)
    assert error_code(again) == (409, "duplicate_record")
    assert field_errors(again) == {("code", "not_unique")}
    cleared = await client.patch(
        f"{path}/{created.json()['id']}",
        headers=manager.headers,
        json={"version": 1, "name_en": None},
    )
    assert field_errors(cleared) == {("name_en", "required"), ("name_ar", "required")}


@pytest.mark.parametrize(
    "change",
    [{"retain_days": 0}, {"retain_days": 36_526}, {"action": "burn"}, {"code": "Five Years"}],
)
async def test_refuses_what_a_policy_cannot_be(
    client: httpx.AsyncClient, manager: Caller, change: dict[str, Any]
) -> None:
    response = await client.post(POLICIES, headers=manager.headers, json=POLICY | change)
    assert error_code(response) == (422, "validation_error")
    assert {field for field, _ in field_errors(response)} == set(change)


async def test_a_category_takes_only_an_active_policy_of_its_organization(
    client: httpx.AsyncClient, library: Library, elsewhere: Library, manager: Caller
) -> None:
    category_id = await library.category()
    cases = {
        await library.policy(active=False): "inactive_reference",
        await elsewhere.policy(): "invalid_reference",
    }
    for policy_id, code in cases.items():
        body = {"retention_policy_id": str(policy_id)}
        created = await client.post(
            CATEGORIES,
            headers=manager.headers,
            json={"code": "contracts", "name_en": "Contracts"} | body,
        )
        changed = await client.patch(
            f"{CATEGORIES}/{category_id}", headers=manager.headers, json={"version": 1} | body
        )
        for response in (created, changed):
            assert field_errors(response) == {("retention_policy_id", code)}


async def test_lists_filter_by_whether_they_are_in_use(
    client: httpx.AsyncClient, library: Library, manager: Caller
) -> None:
    used, unused = await library.category(), await library.category(active=False)
    response = await client.get(CATEGORIES, headers=manager.headers, params={"active": "true"})
    assert [item["id"] for item in response.json()["items"]] == [str(used)]
    everything = await client.get(CATEGORIES, headers=manager.headers)
    assert {item["id"] for item in everything.json()["items"]} == {str(used), str(unused)}


@pytest.mark.parametrize(
    ("change", "reopened"),
    [({"retain_days": 800}, True), ({"action": "delete"}, True), ({"name_en": "Renamed"}, False)],
)
async def test_a_policy_with_new_terms_is_carried_out_again(
    client: httpx.AsyncClient,
    library: Library,
    manager: Caller,
    change: dict[str, Any],
    reopened: bool,
) -> None:
    """Otherwise a document would be deleted on the notice that its old terms gave."""
    owner = await library.person()
    policy_id, other_id = await library.policy(), await library.policy()
    applied: dict[str, Any] = {"retention_applied_at": datetime.now(UTC)}
    under_it = await library.document(owner, retention_policy_id=policy_id, **applied)
    beside = await library.document(owner, retention_policy_id=other_id, **applied)
    response = await client.patch(
        f"{POLICIES}/{policy_id}", headers=manager.headers, json={"version": 1} | change
    )
    assert response.status_code == 200, response.text
    assert ((await library.reload(under_it)).retention_applied_at is None) is reopened
    assert (await library.reload(beside)).retention_applied_at is not None
