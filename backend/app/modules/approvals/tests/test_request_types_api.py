"""Request types over HTTP: their checks, and the catalog requesters choose from (D-090)."""

import uuid
from typing import Any

import httpx
import pytest
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.access.tests.factories import AccessRecords
from app.modules.approvals import permissions
from app.modules.approvals.enums import VersionStatus
from app.modules.approvals.models import (
    GENERIC_REQUEST,
    FormDefinition,
    WorkflowDefinition,
    WorkflowVersion,
)
from app.modules.approvals.tests.requests import form_version, request_type
from app.modules.approvals.tests.support import (
    TEST_TYPE,
    Person,
    Staff,
    caller,
    published_workflow,
    user_step,
)
from tests.support.access import Caller, GrantTable
from tests.support.api import error_code, field_errors

TYPES = "/api/v1/request-types"
CATALOG = "/api/v1/request-catalog"


@pytest.fixture
async def approver(staff: Staff) -> Person:
    return await staff.person()


@pytest.fixture
async def admin(grants: GrantTable, staff: Staff, org_a: AccessRecords) -> Caller:
    person = await staff.person()
    codes = (permissions.WORKFLOWS_VIEW, permissions.REQUEST_TYPES_MANAGE)
    return caller(grants, org_a.organization_id, person, *codes)


@pytest.fixture
async def requester(grants: GrantTable, staff: Staff, org_a: AccessRecords) -> Caller:
    person = await staff.person()
    return caller(grants, org_a.organization_id, person, permissions.REQUESTS_CREATE)


async def _workflow(
    session: AsyncSession, org: AccessRecords, approver: Person, entity_type: str = GENERIC_REQUEST
) -> uuid.UUID:
    steps = [user_step(1, approver)]
    return await published_workflow(session, org.organization_id, steps, entity_type=entity_type)


async def _form(session: AsyncSession, org: AccessRecords) -> uuid.UUID:
    return (await form_version(session, org.organization_id)).form_definition_id


def _body(workflow_id: uuid.UUID, form_id: uuid.UUID | None, **values: Any) -> dict[str, Any]:
    body = {"code": "synthetic_trip", "name_en": "Synthetic trip", "icon": "airplane"}
    ids = {"workflow_definition_id": str(workflow_id), "form_definition_id": form_id}
    return body | {k: str(v) if v else None for k, v in ids.items()} | values


async def test_a_generic_request_type_names_its_form_and_a_workflow_routing_it(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    org_a: AccessRecords,
    approver: Person,
    admin: Caller,
) -> None:
    workflow_id = await _workflow(db_session, org_a, approver)
    form_id = await _form(db_session, org_a)
    await db_session.commit()
    created = await client.post(TYPES, headers=admin.headers, json=_body(workflow_id, form_id))
    assert created.status_code == 201, created.text
    body = created.json()
    assert (body["entity_type"], body["form_definition_id"]) == (GENERIC_REQUEST, str(form_id))
    assert (body["icon"], body["display_order"], body["active"]) == ("airplane", 0, True)
    duplicate = await client.post(TYPES, headers=admin.headers, json=_body(workflow_id, form_id))
    assert error_code(duplicate) == (409, "duplicate_record")
    listed = await client.get(TYPES, headers=admin.headers, params={"q": "trip"})
    assert [item["id"] for item in listed.json()["items"]] == [body["id"]]
    renamed = {"version": 1, "name_ar": "رحلة", "display_order": 5, "active": False}
    response = await client.patch(f"{TYPES}/{body['id']}", headers=admin.headers, json=renamed)
    assert response.status_code == 200, response.text
    assert (response.json()["name_ar"], response.json()["display_order"]) == ("رحلة", 5)


async def test_a_request_type_is_checked_against_its_workflow_and_form(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    org_a: AccessRecords,
    org_b: AccessRecords,
    approver: Person,
    admin: Caller,
) -> None:
    generic = await _workflow(db_session, org_a, approver)
    typed = await _workflow(db_session, org_a, approver, TEST_TYPE)
    form_id = await _form(db_session, org_a)
    elsewhere = await _form(db_session, org_b)
    await db_session.commit()
    cases: list[tuple[dict[str, Any], set[tuple[str, str]]]] = [
        (_body(typed, form_id), {("workflow_definition_id", "invalid_choice")}),
        (_body(generic, None), {("form_definition_id", "required")}),
        (_body(typed, form_id, entity_type=TEST_TYPE), {("form_definition_id", "invalid_choice")}),
        (_body(generic, elsewhere), {("form_definition_id", "invalid_reference")}),
        (_body(uuid.uuid7(), form_id), {("workflow_definition_id", "invalid_reference")}),
        (
            _body(generic, None, entity_type="sales.unknown"),
            {("entity_type", "invalid_choice"), ("workflow_definition_id", "invalid_choice")},
        ),
        (_body(generic, form_id, name_en=None), {("name_en", "required"), ("name_ar", "required")}),
    ]
    for body, expected in cases:
        response = await client.post(TYPES, headers=admin.headers, json=body)
        assert field_errors(response) == expected, body
    created = await client.post(
        TYPES, headers=admin.headers, json=_body(typed, None, entity_type=TEST_TYPE)
    )
    assert created.status_code == 201, created.text
    moved = {"version": 1, "workflow_definition_id": str(generic)}
    response = await client.patch(
        f"{TYPES}/{created.json()['id']}", headers=admin.headers, json=moved
    )
    assert field_errors(response) == {("workflow_definition_id", "invalid_choice")}


async def test_the_catalog_offers_only_the_types_that_can_take_a_request_now(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    org_a: AccessRecords,
    approver: Person,
    requester: Caller,
) -> None:
    org = org_a.organization_id
    workflow_id = await _workflow(db_session, org_a, approver)
    form = await form_version(db_session, org)
    form_id, form_version_id = form.form_definition_id, form.id

    async def kind(
        code: str,
        workflow: uuid.UUID = workflow_id,
        form: uuid.UUID | None = form_id,
        **values: Any,
    ) -> uuid.UUID:
        return (await request_type(db_session, org, workflow, form, code=code, **values)).id

    second = await kind("synthetic_second", display_order=2)
    first = await kind("synthetic_first", display_order=1, name_ar="أول")
    typed_workflow = await _workflow(db_session, org_a, approver, TEST_TYPE)
    typed = await kind("synthetic_typed", typed_workflow, None, entity_type=TEST_TYPE)
    await kind("synthetic_inactive", active=False)
    draft_form = await form_version(db_session, org, status=VersionStatus.DRAFT)
    await kind("synthetic_unpublished_form", form=draft_form.form_definition_id)
    idle_form = await _form(db_session, org_a)
    await kind("synthetic_inactive_form", form=idle_form)
    idle_workflow = await _workflow(db_session, org_a, approver)
    await kind("synthetic_inactive_workflow", idle_workflow)
    retired_workflow = await _workflow(db_session, org_a, approver)
    await kind("synthetic_retired_workflow", retired_workflow)
    await db_session.execute(
        update(FormDefinition).where(FormDefinition.id == idle_form).values(active=False)
    )
    await db_session.execute(
        update(WorkflowDefinition)
        .where(WorkflowDefinition.id == idle_workflow)
        .values(active=False)
    )
    await db_session.execute(
        update(WorkflowVersion)
        .where(WorkflowVersion.workflow_definition_id == retired_workflow)
        .values(status=VersionStatus.RETIRED)
    )
    await db_session.commit()
    response = await client.get(CATALOG, headers=requester.headers)
    assert response.status_code == 200, response.text
    items = response.json()["items"]
    assert [item["id"] for item in items] == [str(typed), str(first), str(second)]
    assert items[1]["name_ar"] == "أول"
    form_response = await client.get(f"{CATALOG}/{first}", headers=requester.headers)
    assert form_response.status_code == 200, form_response.text
    assert form_response.json()["form_version_id"] == str(form_version_id)
    assert form_response.json()["sections"][0]["fields"][0]["key"] == "purpose"
    # A module's own record type has no form here, and an unavailable type is not offered.
    for unavailable in (typed, uuid.uuid7()):
        response = await client.get(f"{CATALOG}/{unavailable}", headers=requester.headers)
        assert error_code(response) == (404, "not_found")
