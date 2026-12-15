"""Generic requests over HTTP: drafts, submission and numbering, and their outcome (D-090)."""

import uuid
from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Any

import httpx
import pytest
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.access.tests.factories import AccessRecords
from app.modules.approvals import permissions
from app.modules.approvals.enums import VersionStatus
from app.modules.approvals.models import GENERIC_REQUEST, FormVersion, RequestType
from app.modules.approvals.tests.requests import PURPOSE, form_schema, form_version, request_type
from app.modules.approvals.tests.support import Staff, caller, published_workflow, user_step
from app.modules.organizations.interface import Department
from tests.support.access import Caller, GrantTable
from tests.support.api import error_code, field_errors

REQUESTS = "/api/v1/generic-requests"
TASKS = "/api/v1/approval-tasks"
BUDGET = {
    "key": "budget",
    "type": "currency",
    "label_en": "Budget",
    "currencies": ["EGP"],
    "is_amount": True,
}
REASON = {"comment": "Synthetic reason"}


@dataclass(frozen=True)
class Setup:
    type_id: uuid.UUID
    form_id: uuid.UUID
    form_version_id: uuid.UUID
    requester: Caller
    approver: Caller


@pytest.fixture
async def setup(
    db_session: AsyncSession, grants: GrantTable, staff: Staff, org_a: AccessRecords
) -> Setup:
    """A request type whose one step is the approver's, with a published form."""
    org = org_a.organization_id
    requester, approver = await staff.person(), await staff.person()
    steps = [user_step(1, approver)]
    workflow_id = await published_workflow(db_session, org, steps, entity_type=GENERIC_REQUEST)
    version = await form_version(db_session, org, form_schema(PURPOSE, BUDGET))
    kind = await request_type(db_session, org, workflow_id, version.form_definition_id)
    ids = (kind.id, version.form_definition_id, version.id)
    await db_session.commit()
    return Setup(
        *ids,
        caller(grants, org, requester, permissions.REQUESTS_CREATE),
        caller(grants, org, approver),
    )


async def _create(
    client: httpx.AsyncClient, setup: Setup, values: dict[str, Any] | None = None
) -> dict[str, Any]:
    body = {"request_type_id": str(setup.type_id), "values": values or {}}
    response = await client.post(REQUESTS, headers=setup.requester.headers, json=body)
    assert response.status_code == 201, response.text
    result: dict[str, Any] = response.json()
    return result


async def _get(client: httpx.AsyncClient, setup: Setup, request_id: str) -> dict[str, Any]:
    response = await client.get(f"{REQUESTS}/{request_id}", headers=setup.requester.headers)
    assert response.status_code == 200, response.text
    result: dict[str, Any] = response.json()
    return result


async def _act(
    client: httpx.AsyncClient, setup: Setup, request_id: str, action: str, **body: Any
) -> httpx.Response:
    version = (await _get(client, setup, request_id))["version"]
    return await client.post(
        f"{REQUESTS}/{request_id}/actions/{action}",
        headers=setup.requester.headers,
        json={"version": version} | body,
    )


async def _decide(client: httpx.AsyncClient, setup: Setup, action: str, **body: Any) -> None:
    """The approver's decision on their one pending task."""
    inbox = await client.get(TASKS, headers=setup.approver.headers, params={"status": "pending"})
    (task,) = inbox.json()["items"]
    response = await client.post(
        f"{TASKS}/{task['id']}/actions/{action}", headers=setup.approver.headers, json=body
    )
    assert response.status_code == 200, response.text


async def _submitted(client: httpx.AsyncClient, setup: Setup) -> str:
    request_id = (await _create(client, setup, {"purpose": "Synthetic purpose"}))["id"]
    assert (await _act(client, setup, request_id, "submit")).status_code == 200
    return str(request_id)


async def test_a_request_is_drafted_edited_numbered_and_approved(
    client: httpx.AsyncClient, grants: GrantTable, staff: Staff, setup: Setup
) -> None:
    draft = await _create(client, setup)
    assert (draft["status"], draft["number"], draft["approval"]) == ("draft", None, None)
    assert (draft["form"]["id"], draft["request_type"]["id"]) == (
        str(setup.form_version_id),
        str(setup.type_id),
    )
    values = {"purpose": "Synthetic trip", "budget": {"amount": "2500.5", "currency": "EGP"}}
    edited = await client.patch(
        f"{REQUESTS}/{draft['id']}",
        headers=setup.requester.headers,
        json={"version": 1, "values": values},
    )
    assert edited.status_code == 200, edited.text
    assert edited.json()["amount"] == {"amount": "2500.5000", "currency": "EGP"}
    submitted = await _act(client, setup, draft["id"], "submit")
    assert submitted.status_code == 200, submitted.text
    body = submitted.json()
    assert body["status"] == "in_review"
    assert body["number"] == f"REQ-{datetime.now(UTC).year}-00001"
    assert body["submitted_at"] is not None
    assert (body["approval"]["status"], body["approval"]["current_step_order"]) == ("in_review", 1)
    for refused in (
        await client.patch(
            f"{REQUESTS}/{draft['id']}",
            headers=setup.requester.headers,
            json={"version": body["version"], "values": values},
        ),
        await client.delete(f"{REQUESTS}/{draft['id']}", headers=setup.requester.headers),
    ):
        assert error_code(refused) == (409, "approvals.request_not_editable")
    inbox = await client.get(TASKS, headers=setup.approver.headers, params={"status": "pending"})
    (task,) = inbox.json()["items"]
    assert task["instance"]["amount"] == {"amount": "2500.5000", "currency": "EGP"}
    assert task["instance"]["reference"] == body["number"]
    detail = (await client.get(f"{TASKS}/{task['id']}", headers=setup.approver.headers)).json()
    shown = detail["generic_request"]
    assert (shown["number"], shown["values"]) == (body["number"], body["values"])
    assert shown["form"]["sections"][0]["fields"][0]["key"] == "purpose"
    overseer = caller(
        grants, setup.approver.organization_id, await staff.person(), permissions.REQUESTS_VIEW
    )
    instance_id = body["approval"]["workflow_instance_id"]
    overseen = await client.get(
        f"/api/v1/workflow-instances/{instance_id}", headers=overseer.headers
    )
    assert overseen.json()["generic_request"]["id"] == draft["id"]
    await _decide(client, setup, "approve")
    approved = await _get(client, setup, draft["id"])
    assert (approved["status"], approved["approval"]["status"]) == ("approved", "approved")
    assert approved["approval"]["completed_at"] is not None


async def test_a_submission_must_be_complete_and_is_numbered_only_when_it_is(
    client: httpx.AsyncClient, setup: Setup
) -> None:
    draft = await _create(client, setup, {"budget": {"amount": "10", "currency": "EGP"}})
    response = await _act(client, setup, draft["id"], "submit")
    assert field_errors(response) == {("values.purpose", "required")}
    unchanged = await _get(client, setup, draft["id"])
    assert (unchanged["status"], unchanged["number"], unchanged["version"]) == ("draft", None, 1)
    malformed = {"request_type_id": str(setup.type_id), "values": {"purpose": 7, "extra": "x"}}
    response = await client.post(REQUESTS, headers=setup.requester.headers, json=malformed)
    assert field_errors(response) == {
        ("values.purpose", "invalid_format"),
        ("values.extra", "unknown_field"),
    }


async def test_a_returned_request_is_edited_and_resubmitted_under_its_number(
    client: httpx.AsyncClient, setup: Setup
) -> None:
    request_id = await _submitted(client, setup)
    number = (await _get(client, setup, request_id))["number"]
    await _decide(client, setup, "return", **REASON)
    returned = await _get(client, setup, request_id)
    assert (returned["status"], returned["approval"]["status"]) == ("returned", "returned")
    edited = await client.patch(
        f"{REQUESTS}/{request_id}",
        headers=setup.requester.headers,
        json={"version": returned["version"], "values": {"purpose": "Synthetic, clarified"}},
    )
    assert edited.status_code == 200, edited.text
    resubmitted = await _act(client, setup, request_id, "submit")
    assert resubmitted.status_code == 200, resubmitted.text
    assert (resubmitted.json()["status"], resubmitted.json()["number"]) == ("in_review", number)
    await _decide(client, setup, "reject", **REASON)
    assert (await _get(client, setup, request_id))["status"] == "rejected"


async def test_a_request_is_cancelled_once_returned_or_where_its_workflow_allows(
    client: httpx.AsyncClient, setup: Setup
) -> None:
    request_id = await _submitted(client, setup)
    refused = await _act(client, setup, request_id, "cancel")
    assert error_code(refused) == (409, "approvals.cancel_in_review_forbidden")
    await _decide(client, setup, "return", **REASON)
    cancelled = await _act(client, setup, request_id, "cancel", comment="Synthetic: not needed")
    assert cancelled.status_code == 200, cancelled.text
    assert (cancelled.json()["status"], cancelled.json()["approval"]["status"]) == (
        "cancelled",
        "cancelled",
    )
    again = await _act(client, setup, request_id, "cancel")
    assert error_code(again) == (409, "invalid_state_transition")
    draft = await _create(client, setup)
    assert error_code(await _act(client, setup, draft["id"], "cancel")) == (
        409,
        "invalid_state_transition",
    )


async def test_requests_are_their_requesters_own(
    client: httpx.AsyncClient, grants: GrantTable, staff: Staff, setup: Setup
) -> None:
    kept, deleted = await _create(client, setup), await _create(client, setup)
    other = caller(
        grants, setup.requester.organization_id, await staff.person(), permissions.REQUESTS_CREATE
    )
    for response in (
        await client.get(f"{REQUESTS}/{kept['id']}", headers=other.headers),
        await client.delete(f"{REQUESTS}/{kept['id']}", headers=other.headers),
    ):
        assert error_code(response) == (404, "not_found")
    assert (await client.get(REQUESTS, headers=other.headers)).json()["items"] == []
    gone = await client.delete(f"{REQUESTS}/{deleted['id']}", headers=setup.requester.headers)
    assert gone.status_code == 204
    listed = (await client.get(REQUESTS, headers=setup.requester.headers)).json()["items"]
    assert [(item["id"], item["request_type"]["id"]) for item in listed] == [
        (kept["id"], str(setup.type_id))
    ]


async def test_a_request_keeps_the_form_version_it_was_drafted_under(
    client: httpx.AsyncClient, db_session: AsyncSession, setup: Setup
) -> None:
    early = await _create(client, setup, {"purpose": "Synthetic purpose"})
    nights = {"key": "nights", "type": "number", "label_en": "Nights", "required": True}
    await db_session.execute(
        update(FormVersion)
        .where(FormVersion.id == setup.form_version_id)
        .values(status=VersionStatus.RETIRED)
    )
    organization_id = setup.requester.organization_id
    second = await form_version(
        db_session,
        organization_id,
        form_schema(PURPOSE, nights),
        definition_id=setup.form_id,
        version_no=2,
    )
    second_id = second.id
    await db_session.commit()
    assert (await _act(client, setup, early["id"], "submit")).status_code == 200
    late = await _create(client, setup, {"purpose": "Synthetic purpose"})
    assert late["form"]["id"] == str(second_id)
    response = await _act(client, setup, late["id"], "submit")
    assert field_errors(response) == {("values.nights", "required")}


async def test_only_an_available_request_type_takes_new_requests(
    client: httpx.AsyncClient, db_session: AsyncSession, setup: Setup
) -> None:
    draft = await _create(client, setup, {"purpose": "Synthetic purpose"})
    returned_id = await _submitted(client, setup)
    await _decide(client, setup, "return", **REASON)
    await db_session.execute(
        update(RequestType).where(RequestType.id == setup.type_id).values(active=False)
    )
    await db_session.commit()
    body = {"request_type_id": str(setup.type_id)}
    response = await client.post(REQUESTS, headers=setup.requester.headers, json=body)
    assert error_code(response) == (409, "approvals.request_type_unavailable")
    response = await _act(client, setup, draft["id"], "submit")
    assert error_code(response) == (409, "approvals.request_type_unavailable")
    # A request already in its approval goes on: a returned one may still be resubmitted.
    assert (await _act(client, setup, returned_id, "submit")).status_code == 200
    unknown = {"request_type_id": str(uuid.uuid7())}
    response = await client.post(REQUESTS, headers=setup.requester.headers, json=unknown)
    assert field_errors(response) == {("request_type_id", "invalid_reference")}


async def test_the_people_and_departments_chosen_are_named(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    grants: GrantTable,
    staff: Staff,
    org_a: AccessRecords,
) -> None:
    """For the requester and the approver alike, also once the person has left."""
    org = org_a.organization_id
    requester, approver = await staff.person(), await staff.person()
    employee = await staff.factories.employees.placed_in(db_session, org_a)
    department = await db_session.get_one(Department, await staff.department())
    expected = {
        str(employee.id): {"name_en": employee.full_name_en, "name_ar": employee.full_name_ar},
        str(department.id): {"name_en": department.name_en, "name_ar": department.name_ar},
    }
    steps = [user_step(1, approver)]
    workflow_id = await published_workflow(db_session, org, steps, entity_type=GENERIC_REQUEST)
    fields = (
        {"key": "stand_in", "type": "employee", "label_en": "Stand-in"},
        {"key": "charged_to", "type": "department", "label_en": "Charged to"},
        # An id typed as text names nobody.
        {"key": "note", "type": "text", "label_en": "Note"},
    )
    version = await form_version(db_session, org, form_schema(*fields))
    kind = await request_type(db_session, org, workflow_id, version.form_definition_id)
    ids = (kind.id, version.form_definition_id, version.id)
    await db_session.commit()
    setup = Setup(
        *ids,
        caller(grants, org, requester, permissions.REQUESTS_CREATE),
        caller(grants, org, approver),
    )
    values = {
        "stand_in": str(employee.id),
        "charged_to": str(department.id),
        "note": str(requester.employee_id),
    }
    draft = await _create(client, setup, values)
    assert draft["names"] == expected
    assert (await _act(client, setup, draft["id"], "submit")).status_code == 200
    employee.status, employee.left_on = "left", date(2026, 12, 1)
    await db_session.commit()
    inbox = await client.get(TASKS, headers=setup.approver.headers)
    (task,) = inbox.json()["items"]
    detail = (await client.get(f"{TASKS}/{task['id']}", headers=setup.approver.headers)).json()
    assert detail["generic_request"]["names"] == expected
