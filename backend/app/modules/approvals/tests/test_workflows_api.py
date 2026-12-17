"""Workflow administration over HTTP: definitions, drafts, steps, and publishing (D-089)."""

from typing import Any

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.i18n import translate
from app.modules.access.tests.factories import AccessFactories, AccessRecords
from app.modules.approvals import permissions
from app.modules.approvals.enums import EscalationAction, ParallelMode
from app.modules.approvals.tests.support import TEST_TYPE, Staff, caller, step, user_step
from tests.support.access import Caller, GrantTable
from tests.support.api import error_code, field_errors

WORKFLOWS = "/api/v1/workflow-definitions"
VERSIONS = "/api/v1/workflow-versions"
BODY = {"code": "synthetic_purchase", "name_en": "Synthetic purchase", "entity_type": TEST_TYPE}


@pytest.fixture
async def admin(grants: GrantTable, staff: Staff, org_a: AccessRecords) -> Caller:
    person = await staff.person()
    codes = (permissions.WORKFLOWS_VIEW, permissions.WORKFLOWS_MANAGE)
    return caller(grants, org_a.organization_id, person, *codes)


async def _created(client: httpx.AsyncClient, admin: Caller, **body: Any) -> tuple[str, str]:
    """A new workflow's id and its first draft's id."""
    response = await client.post(WORKFLOWS, headers=admin.headers, json=BODY | body)
    assert response.status_code == 201, response.text
    workflow_id = response.json()["id"]
    versions = await client.get(f"{WORKFLOWS}/{workflow_id}/versions", headers=admin.headers)
    (draft,) = versions.json()
    return workflow_id, draft["id"]


async def _put_steps(
    client: httpx.AsyncClient, admin: Caller, version_id: str, *steps: dict[str, Any]
) -> httpx.Response:
    return await client.put(
        f"{VERSIONS}/{version_id}/steps", headers=admin.headers, json={"steps": list(steps)}
    )


async def test_the_catalog_offers_the_registered_types_and_resolvers(
    client: httpx.AsyncClient, admin: Caller
) -> None:
    response = await client.get("/api/v1/approval-catalog", headers=admin.headers)
    assert response.status_code == 200
    body = response.json()
    types = {item["entity_type"]: item for item in body["entity_types"]}
    assert set(types) == {TEST_TYPE, "approvals.test_other", "approvals.generic_request"}
    generic = {fact["name"] for fact in types["approvals.generic_request"]["facts"]}
    assert "request_type" in generic
    facts = {fact["name"]: fact for fact in types[TEST_TYPE]["facts"]}
    assert facts["category"] == {"name": "category", "kind": "choice", "choices": ["it", "travel"]}
    assert facts["amount"]["kind"] == "decimal"
    resolvers = {item["code"]: item["config_schema"] for item in body["resolvers"]}
    assert set(resolvers) == {
        "department_head",
        "direct_manager",
        "manager_level",
        "role_in_scope",
        "specific_user",
    }
    assert resolvers["manager_level"]["properties"]["level"]["maximum"] == 10


async def test_the_catalog_offers_the_roles_people_here_can_hold(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    factories: AccessFactories,
    admin: Caller,
    org_a: AccessRecords,
    org_b: AccessRecords,
) -> None:
    for code, organization_id in (
        ("synthetic_role_here", org_a.organization_id),
        ("synthetic_role_elsewhere", org_b.organization_id),
    ):
        await factories.roles.create(db_session, code=code, organization_id=organization_id)
    await db_session.commit()
    response = await client.get("/api/v1/approval-catalog", headers=admin.headers)
    codes = [item["code"] for item in response.json()["roles"]]
    assert {"finance_manager", "employee", "synthetic_role_here"} <= set(codes)
    assert not {"synthetic_role_elsewhere", "external_customer", "external_supplier"} & set(codes)
    assert codes == sorted(codes)


async def test_a_step_for_one_person_names_them(
    client: httpx.AsyncClient, admin: Caller, db_session: AsyncSession, staff: Staff
) -> None:
    approver = await staff.person(display_name="Synthetic Approver")
    await db_session.commit()
    _, draft_id = await _created(client, admin)
    response = await _put_steps(
        client, admin, draft_id, user_step(1, approver), step(2, "direct_manager")
    )
    assert response.status_code == 200, response.text
    read = (await client.get(f"{VERSIONS}/{draft_id}", headers=admin.headers)).json()
    assert response.json() == read
    named, unnamed = read["steps"]
    assert named["approver"]["display_name"] == "Synthetic Approver"
    assert named["resolver_config"] == {"user_id": str(approver.user_id)}
    assert unnamed["approver"] is None


async def test_a_workflow_starts_with_an_empty_draft(
    client: httpx.AsyncClient, admin: Caller
) -> None:
    workflow_id, draft_id = await _created(client, admin)
    response = await client.get(f"{VERSIONS}/{draft_id}", headers=admin.headers)
    assert response.json() | {"steps": []} == response.json()
    assert (response.json()["version_no"], response.json()["status"]) == (1, "draft")
    duplicate = await client.post(WORKFLOWS, headers=admin.headers, json=BODY)
    assert error_code(duplicate) == (409, "duplicate_record")
    listed = await client.get(WORKFLOWS, headers=admin.headers, params={"q": "purchase"})
    assert [item["id"] for item in listed.json()["items"]] == [workflow_id]


@pytest.mark.parametrize(
    ("body", "fields"),
    [
        ({"entity_type": "hr.unregistered"}, {("entity_type", "invalid_choice")}),
        ({"name_en": None}, {("name_en", "required"), ("name_ar", "required")}),
        ({"code": "Bad Code"}, {("code", "invalid_format")}),
    ],
)
async def test_a_workflow_needs_a_registered_type_and_a_name(
    client: httpx.AsyncClient, admin: Caller, body: dict[str, Any], fields: set[tuple[str, str]]
) -> None:
    response = await client.post(WORKFLOWS, headers=admin.headers, json=BODY | body)
    assert error_code(response) == (422, "validation_error")
    assert field_errors(response) == fields


async def test_steps_are_checked_all_at_once(
    client: httpx.AsyncClient, admin: Caller, staff: Staff
) -> None:
    _, draft_id = await _created(client, admin)
    bad_condition = {"field": "colour", "op": "eq", "value": "red"}
    response = await _put_steps(
        client,
        admin,
        draft_id,
        step(1, "hr.unregistered"),
        step(1, "manager_level", {"level": 11}, mode=ParallelMode.ANY),
        step(2, "role_in_scope", {"role": "synthetic_missing_role"}),
        step(3, "specific_user", {"user_id": "01a278e8-4067-75c4-a24b-6e0acaad4a09"}),
        step(4, "direct_manager", condition=bad_condition, escalation=EscalationAction.NOTIFY),
        step(5, "direct_manager", {"unexpected": True}) | {"name_en": None},
    )
    assert error_code(response) == (422, "validation_error")
    messages = {
        (detail["field"], detail["message"]) for detail in response.json()["error"]["details"]
    }

    def problem(field: str, key: str, **params: str) -> tuple[str, str]:
        return field, translate(f"errors.approvals.{key}", "en", params)

    assert messages >= {
        problem("steps.0.resolver_type", "unknown_resolver"),
        problem("steps.1.resolver_config", "resolver_config"),
        problem("steps.0.parallel_mode", "stage_mode_mismatch"),
        problem("steps.1.parallel_mode", "stage_mode_mismatch"),
        problem("steps.2.resolver_config", "resolver_unknown_role"),
        problem("steps.3.resolver_config", "resolver_unknown_user"),
        problem("steps.4.condition.field", "condition_unknown_fact", fact="colour"),
        problem("steps.4.sla_hours", "escalation_needs_sla"),
        problem("steps.5.resolver_config", "resolver_config"),
    }
    assert ("steps.5.name_en", "required") in field_errors(response)


async def test_a_draft_is_published_and_a_new_one_copies_it(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    factories: AccessFactories,
    admin: Caller,
    staff: Staff,
    org_a: AccessRecords,
) -> None:
    workflow_id, draft_id = await _created(client, admin)
    publish = f"{VERSIONS}/{draft_id}/actions/publish"
    assert error_code(await client.post(publish, headers=admin.headers)) == (
        422,
        "approvals.version_empty",
    )
    role = await factories.roles.custom(db_session, org_a.organization_id, {})
    role_code = role.code
    await db_session.commit()
    condition = {"all": [{"field": "amount", "op": "gte", "value": "5E+4", "currency": "EGP"}]}
    steps = [
        step(1, "direct_manager", sla_hours=24, escalation=EscalationAction.REASSIGN_TO_MANAGER),
        step(2, "role_in_scope", {"role": role_code}, condition=condition),
    ]
    response = await _put_steps(client, admin, draft_id, *steps)
    assert response.status_code == 200, response.text
    saved = response.json()["steps"]
    assert saved[1]["resolver_config"] == {"role": role_code, "scope": "organization"}
    assert saved[1]["condition"] == condition
    published = await client.post(publish, headers=admin.headers)
    assert published.status_code == 200, published.text
    assert published.json()["status"] == "published"
    assert published.json()["published_by_id"] == str(admin.user_id)
    frozen = await _put_steps(client, admin, draft_id, *steps)
    assert error_code(frozen) == (409, "approvals.version_not_draft")
    new = await client.post(f"{WORKFLOWS}/{workflow_id}/versions", headers=admin.headers)
    assert (new.status_code, new.json()["version_no"]) == (201, 2)
    again = await client.post(f"{WORKFLOWS}/{workflow_id}/versions", headers=admin.headers)
    assert error_code(again) == (409, "approvals.draft_exists")
    copied = (await client.get(f"{VERSIONS}/{new.json()['id']}", headers=admin.headers)).json()
    assert [s["resolver_type"] for s in copied["steps"]] == ["direct_manager", "role_in_scope"]
    await client.post(f"{VERSIONS}/{new.json()['id']}/actions/publish", headers=admin.headers)
    versions = await client.get(f"{WORKFLOWS}/{workflow_id}/versions", headers=admin.headers)
    assert [(v["version_no"], v["status"]) for v in versions.json()] == [
        (2, "published"),
        (1, "retired"),
    ]


async def test_only_what_is_asked_for_with_a_form_may_need_no_approval(
    client: httpx.AsyncClient, admin: Caller
) -> None:
    """And only when whoever publishes it says so (D-111)."""
    _, own = await _created(client, admin, entity_type="approvals.generic_request")
    _, others = await _created(client, admin, code="synthetic_other")
    for version_id, body in (
        (own, None),
        (own, {}),
        (own, {"without_approval": False}),
        (others, {"without_approval": True}),
    ):
        url = f"{VERSIONS}/{version_id}/actions/publish"
        refused = await client.post(url, headers=admin.headers, json=body)
        assert error_code(refused) == (422, "approvals.version_empty")
    url = f"{VERSIONS}/{own}/actions/publish"
    published = await client.post(url, headers=admin.headers, json={"without_approval": True})
    assert published.status_code == 200, published.text
    assert (published.json()["status"], published.json()["steps"]) == ("published", [])


async def test_a_workflow_is_renamed_and_switched_off_with_its_version(
    client: httpx.AsyncClient, admin: Caller
) -> None:
    workflow_id, _ = await _created(client, admin)
    url = f"{WORKFLOWS}/{workflow_id}"
    body = {"version": 1, "active": False, "name_ar": "شراء تجريبي"}
    response = await client.patch(url, headers=admin.headers, json=body)
    assert response.status_code == 200, response.text
    assert (response.json()["active"], response.json()["version"]) == (False, 2)
    stale = await client.patch(url, headers=admin.headers, json=body)
    assert error_code(stale) == (409, "version_conflict")
    nameless = {"version": 2, "name_en": None, "name_ar": None}
    assert error_code(await client.patch(url, headers=admin.headers, json=nameless)) == (
        422,
        "validation_error",
    )
