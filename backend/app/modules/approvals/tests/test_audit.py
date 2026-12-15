"""Every approval action is audited, whoever or whatever took it (the Phase 2 gate; SECURITY §13).

Requests are sent, commented on, handed over, escalated, decided, and cancelled as people and the
escalation job do it. The audit trail, which nobody can change, then has one event for each action,
naming who acted.
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.access.tests.factories import AccessRecords
from app.modules.approvals import permissions
from app.modules.approvals.enums import ActionType, EscalationAction
from app.modules.approvals.models import GENERIC_REQUEST, WorkflowAction, WorkflowTask
from app.modules.approvals.services.escalation import escalate_overdue
from app.modules.approvals.tests.requests import VALUES, form_version, request_type
from app.modules.approvals.tests.support import (
    Staff,
    caller,
    published_workflow,
    user_step,
)
from app.shared.models.audit import ActorType, AuditEvent
from app.shared.registries import ModuleRegistry
from tests.support.access import Caller, GrantTable
from tests.support.jobs import job_sessions

REQUESTS = "/api/v1/generic-requests"
TASKS = "/api/v1/approval-tasks"
REASON = "Synthetic reason"


@dataclass
class Desk:
    """The people of one request type, acting over HTTP."""

    client: httpx.AsyncClient
    session: AsyncSession
    request_type_id: uuid.UUID
    callers: dict[str, Caller]

    async def post(self, who: str, url: str, **body: object) -> dict[str, Any]:
        response = await self.client.post(url, headers=self.callers[who].headers, json=body)
        assert response.status_code in (200, 201), response.text
        result: dict[str, Any] = response.json()
        return result

    async def act(self, who: str, task_id: uuid.UUID, action: str, **body: object) -> None:
        await self.post(who, f"{TASKS}/{task_id}/actions/{action}", **body)

    async def version(self, url: str) -> int:
        response = await self.client.get(url, headers=self.callers["requester"].headers)
        version: int = response.json()["version"]
        return version

    async def draft(self) -> str:
        body = {"request_type_id": str(self.request_type_id), "values": VALUES}
        return f"{REQUESTS}/{(await self.post('requester', REQUESTS, **body))['id']}"

    async def send(self, url: str) -> uuid.UUID:
        """Sends a request, new or returned; the manager's task."""
        await self.post("requester", f"{url}/actions/submit", version=await self.version(url))
        statement = (
            select(WorkflowTask.id)
            .where(WorkflowTask.assignee_user_id == self.callers["manager"].user_id)
            .order_by(WorkflowTask.id.desc())
            .limit(1)
        )
        return (await self.session.execute(statement)).scalar_one()


@pytest.fixture
async def desk(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    grants: GrantTable,
    staff: Staff,
    org_a: AccessRecords,
) -> Desk:
    org = org_a.organization_id
    head = await staff.person()
    people = {"head": head, "manager": await staff.person(manager=head)}
    for name in ("colleague", "administrator", "requester"):
        people[name] = await staff.person()
    codes = {
        "administrator": permissions.WORKFLOWS_MANAGE,
        "requester": permissions.REQUESTS_CREATE,
    }
    callers = {
        name: caller(grants, org, person, codes.get(name, permissions.TASKS_ACT))
        for name, person in people.items()
    }
    escalating = EscalationAction.REASSIGN_TO_MANAGER
    step = user_step(1, people["manager"], sla_hours=2, escalation=escalating)
    workflow_id = await published_workflow(
        db_session, org, [step], entity_type=GENERIC_REQUEST, cancellable_in_review=True
    )
    form = await form_version(db_session, org)
    kind = await request_type(db_session, org, workflow_id, form.form_definition_id)
    await db_session.commit()
    return Desk(client, db_session, kind.id, callers)


async def test_every_approval_action_is_audited(
    db_session: AsyncSession, registry: ModuleRegistry, desk: Desk, org_a: AccessRecords
) -> None:
    to_colleague = str(desk.callers["colleague"].user_id)
    # Commented on, handed to a colleague, returned, and approved once it is sent again.
    url = await desk.draft()
    task = await desk.send(url)
    await desk.act("manager", task, "comment", comment=REASON)
    await desk.act("manager", task, "delegate", user_id=to_colleague)
    await desk.act("colleague", task, "return", comment=REASON)
    await desk.act("manager", await desk.send(url), "approve")
    # Given to somebody else by an administrator, and rejected.
    task = await desk.send(await desk.draft())
    await desk.act("administrator", task, "reassign", user_id=to_colleague)
    await desk.act("colleague", task, "reject", comment=REASON)
    # Overdue, so it goes to the manager's own manager; then cancelled.
    url = await desk.draft()
    await desk.send(url)
    await db_session.commit()  # The job's sessions are inside this one: end its read first.
    later = datetime.now(UTC) + timedelta(hours=3)
    assert await escalate_overdue(job_sessions(db_session), registry, later) == 1
    await desk.post("requester", f"{url}/actions/cancel", version=await desk.version(url))

    org = org_a.organization_id
    taken = select(WorkflowAction).where(WorkflowAction.organization_id == org)
    actions = {action.id: action for action in (await db_session.execute(taken)).scalars()}
    assert {action.action for action in actions.values()} == set(ActionType)
    audited = select(AuditEvent).where(
        AuditEvent.organization_id == org, AuditEvent.entity_type == "approvals.workflow_action"
    )
    events = {event.id: event for event in (await db_session.execute(audited)).scalars()}
    assert len(events) == len(actions)
    for event in events.values():
        assert event.action == "approvals.workflow_action.created"
        assert event.entity_id is not None
        action = actions.pop(event.entity_id)
        assert event.actor_user_id == action.actor_user_id
        by_the_job = action.action == ActionType.ESCALATE
        assert event.actor_type == (ActorType.SYSTEM if by_the_job else ActorType.USER)
        assert event.changes is not None
        assert event.changes["after"]["action"] == action.action
        assert event.changes["after"]["workflow_instance_id"] == str(action.workflow_instance_id)
