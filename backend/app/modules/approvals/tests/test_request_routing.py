"""Phase 2 acceptance (D-090): one configurable workflow routes three request types.

Step 1 is the manager's, and escalates to their own manager after two hours. Step 2 is two approvers
in parallel, for purchases only. Step 3 is the director's, above 10,000 EGP. The manager delegates
purchases, and only purchases, to a deputy. A returned request is resubmitted, and every request
keeps the workflow version it was submitted under. Requesters and approvers act over HTTP.
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pytest
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.access.tests.factories import AccessRecords
from app.modules.approvals import permissions
from app.modules.approvals.enums import EscalationAction, VersionStatus
from app.modules.approvals.models import GENERIC_REQUEST, WorkflowDefinition, WorkflowVersion
from app.modules.approvals.services.escalation import escalate_overdue
from app.modules.approvals.tests.requests import PURPOSE, form_schema, form_version, request_type
from app.modules.approvals.tests.support import (
    Person,
    Staff,
    add_version,
    caller,
    published_workflow,
    user_step,
)
from app.shared.registries import ModuleRegistry
from tests.support.access import Caller, GrantTable
from tests.support.jobs import job_sessions

REQUESTS = "/api/v1/generic-requests"
TASKS = "/api/v1/approval-tasks"
COST = {"key": "cost", "type": "currency", "label_en": "Cost", "currencies": ["EGP"]}
APPROVERS = ("manager", "head", "finance", "it_lead", "director", "deputy")


@dataclass(frozen=True)
class Scenario:
    workflow_id: uuid.UUID
    types: dict[str, uuid.UUID]  # trip, purchase, training
    staff: dict[str, Person]
    people: dict[str, Caller]  # The same staff as API callers.


@pytest.fixture
async def scenario(
    db_session: AsyncSession, grants: GrantTable, staff: Staff, org_a: AccessRecords
) -> Scenario:
    org = org_a.organization_id
    head = await staff.person()
    people = {"head": head, "manager": await staff.person(manager=head)}
    for name in ("finance", "it_lead", "director", "deputy", "requester", "overseer"):
        people[name] = await staff.person()
    purchases = {"field": "request_type", "op": "eq", "value": "synthetic_purchase"}
    large = {"field": "amount", "op": "gt", "value": "10000", "currency": "EGP"}
    escalating = {"sla_hours": 2, "escalation": EscalationAction.REASSIGN_TO_MANAGER}
    steps = [
        user_step(1, people["manager"], **escalating),
        user_step(2, people["finance"], condition=purchases),
        user_step(2, people["it_lead"], condition=purchases),
        user_step(3, people["director"], condition=large),
    ]
    workflow_id = await published_workflow(db_session, org, steps, entity_type=GENERIC_REQUEST)
    types = {}
    for name in ("trip", "purchase", "training"):
        cost = COST | {"is_amount": True}
        version = await form_version(db_session, org, form_schema(PURPOSE, cost))
        kind = await request_type(
            db_session, org, workflow_id, version.form_definition_id, code=f"synthetic_{name}"
        )
        types[name] = kind.id
    await db_session.commit()
    callers = {name: caller(grants, org, people[name]) for name in APPROVERS}
    callers["requester"] = caller(grants, org, people["requester"], permissions.REQUESTS_CREATE)
    callers["overseer"] = caller(grants, org, people["overseer"], permissions.REQUESTS_VIEW)
    return Scenario(workflow_id, types, people, callers)


async def _raise(client: httpx.AsyncClient, sc: Scenario, kind: str, cost: str) -> str:
    """Drafts and submits a request; its id."""
    values = {"purpose": f"Synthetic {kind}", "cost": {"amount": cost, "currency": "EGP"}}
    body = {"request_type_id": str(sc.types[kind]), "values": values}
    headers = sc.people["requester"].headers
    created = await client.post(REQUESTS, headers=headers, json=body)
    assert created.status_code == 201, created.text
    request_id: str = created.json()["id"]
    submitted = await client.post(
        f"{REQUESTS}/{request_id}/actions/submit", headers=headers, json={"version": 1}
    )
    assert submitted.status_code == 200, submitted.text
    return request_id


async def _request(client: httpx.AsyncClient, sc: Scenario, request_id: str) -> dict[str, Any]:
    response = await client.get(f"{REQUESTS}/{request_id}", headers=sc.people["requester"].headers)
    result: dict[str, Any] = response.json()
    return result


async def _inbox(client: httpx.AsyncClient, sc: Scenario, who: str) -> dict[str, dict[str, Any]]:
    """`who`'s pending tasks, by the id of the request they decide."""
    response = await client.get(
        TASKS, headers=sc.people[who].headers, params={"status": "pending", "limit": 50}
    )
    return {task["instance"]["entity_id"]: task for task in response.json()["items"]}


async def _decide(
    client: httpx.AsyncClient, sc: Scenario, who: str, request_id: str, action: str = "approve"
) -> None:
    task = (await _inbox(client, sc, who))[request_id]
    body = {"comment": "Synthetic reason"} if action != "approve" else {}
    response = await client.post(
        f"{TASKS}/{task['id']}/actions/{action}", headers=sc.people[who].headers, json=body
    )
    assert response.status_code == 200, response.text


async def _status(client: httpx.AsyncClient, sc: Scenario, request_id: str) -> str:
    status: str = (await _request(client, sc, request_id))["status"]
    return status


async def _instance(client: httpx.AsyncClient, sc: Scenario, request_id: str) -> dict[str, Any]:
    instance_id = (await _request(client, sc, request_id))["approval"]["workflow_instance_id"]
    response = await client.get(
        f"/api/v1/workflow-instances/{instance_id}", headers=sc.people["overseer"].headers
    )
    result: dict[str, Any] = response.json()
    return result


async def test_one_workflow_routes_three_request_types(
    client: httpx.AsyncClient, scenario: Scenario
) -> None:
    sc = scenario
    now = datetime.now(UTC)
    delegation = {
        "delegate_user_id": str(sc.people["deputy"].user_id),
        "starts_at": (now - timedelta(minutes=1)).isoformat(),
        "ends_at": (now + timedelta(days=3)).isoformat(),
        "request_type_id": str(sc.types["purchase"]),
    }
    response = await client.post(
        "/api/v1/approval-delegations", headers=sc.people["manager"].headers, json=delegation
    )
    assert response.status_code == 201, response.text
    trip = await _raise(client, sc, "trip", "2000")
    purchase = await _raise(client, sc, "purchase", "5000")
    training = await _raise(client, sc, "training", "20000")
    assert set(await _inbox(client, sc, "manager")) == {trip, purchase, training}
    # The deputy acts for the manager on purchases only.
    deputy_inbox = await _inbox(client, sc, "deputy")
    assert set(deputy_inbox) == {purchase}
    assert deputy_inbox[purchase]["on_behalf_of_user_id"] == str(sc.people["manager"].user_id)

    # Sequential, then parallel for a purchase: both parallel approvers must approve.
    await _decide(client, sc, "deputy", purchase)
    assert purchase in await _inbox(client, sc, "finance")
    assert purchase in await _inbox(client, sc, "it_lead")
    await _decide(client, sc, "finance", purchase)
    assert await _status(client, sc, purchase) == "in_review"
    await _decide(client, sc, "it_lead", purchase)
    assert await _status(client, sc, purchase) == "approved"  # 5,000 EGP: no director.

    # A small trip needs the manager only.
    await _decide(client, sc, "manager", trip)
    assert await _status(client, sc, trip) == "approved"

    # Large training goes on to the director, who returns it; resubmitted smaller, the manager's
    # approval is enough.
    await _decide(client, sc, "manager", training)
    assert training not in await _inbox(client, sc, "finance")
    await _decide(client, sc, "director", training, "return")
    returned = await _request(client, sc, training)
    assert returned["status"] == "returned"
    headers = sc.people["requester"].headers
    values = returned["values"] | {"cost": {"amount": "8000", "currency": "EGP"}}
    edited = await client.patch(
        f"{REQUESTS}/{training}",
        headers=headers,
        json={"version": returned["version"], "values": values},
    )
    assert edited.status_code == 200, edited.text
    resubmitted = await client.post(
        f"{REQUESTS}/{training}/actions/submit",
        headers=headers,
        json={"version": edited.json()["version"]},
    )
    assert resubmitted.status_code == 200, resubmitted.text
    await _decide(client, sc, "manager", training)
    assert await _status(client, sc, training) == "approved"

    # Every action is on the record: the deputy's approval names whom it was for.
    actions = (await _instance(client, sc, purchase))["actions"]
    assert [a["action"] for a in actions] == ["submit", "approve", "approve", "approve"]
    assert (actions[1]["actor_user_id"], actions[1]["on_behalf_of_user_id"]) == (
        str(sc.people["deputy"].user_id),
        str(sc.people["manager"].user_id),
    )
    training_actions = [a["action"] for a in (await _instance(client, sc, training))["actions"]]
    assert training_actions == ["submit", "approve", "return", "resubmit", "approve"]


async def test_an_overdue_first_step_escalates_to_the_managers_manager(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    registry: ModuleRegistry,
    scenario: Scenario,
) -> None:
    sc = scenario
    trip = await _raise(client, sc, "trip", "2000")
    later = datetime.now(UTC) + timedelta(hours=3)
    assert await escalate_overdue(job_sessions(db_session), registry, later) == 1
    assert trip not in await _inbox(client, sc, "manager")
    assert trip in await _inbox(client, sc, "head")
    await _decide(client, sc, "head", trip)
    assert await _status(client, sc, trip) == "approved"


async def test_each_request_keeps_the_workflow_version_it_was_submitted_under(
    client: httpx.AsyncClient, db_session: AsyncSession, scenario: Scenario
) -> None:
    sc = scenario
    early = await _raise(client, sc, "training", "20000")
    first_version = (await _instance(client, sc, early))["workflow_version_id"]
    # Version 2 drops the director's step.
    await db_session.execute(
        update(WorkflowVersion)
        .where(WorkflowVersion.workflow_definition_id == sc.workflow_id)
        .values(status=VersionStatus.RETIRED)
    )
    definition = await db_session.get_one(WorkflowDefinition, sc.workflow_id)
    await add_version(db_session, definition, [user_step(1, sc.staff["manager"])], version_no=2)
    await db_session.commit()
    late = await _raise(client, sc, "training", "20000")
    assert (await _instance(client, sc, late))["workflow_version_id"] != first_version
    await _decide(client, sc, "manager", late)
    assert await _status(client, sc, late) == "approved"
    await _decide(client, sc, "manager", early)
    assert early in await _inbox(client, sc, "director")
    await _decide(client, sc, "director", early)
    assert await _status(client, sc, early) == "approved"
