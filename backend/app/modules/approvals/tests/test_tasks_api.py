"""The approver's side over HTTP: the inbox, decisions, delegation, and reassignment (D-089)."""

import uuid
from datetime import UTC, datetime, timedelta

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.access.tests.factories import AccessRecords
from app.modules.approvals import permissions
from app.modules.approvals.enums import ActionType
from app.modules.approvals.models import ApprovalDelegation, WorkflowAction
from app.modules.approvals.tests.support import (
    HookLog,
    Person,
    Review,
    Staff,
    caller,
    published_workflow,
    step,
    subject,
    user_step,
)
from app.modules.settings.tests.configuration import switch_module
from app.shared.models.audit import AuditEvent
from app.shared.services.approvables import Outcome
from tests.support.access import GrantTable
from tests.support.api import error_code, field_errors

TASKS = "/api/v1/approval-tasks"
REASON = {"comment": "Synthetic reason"}


async def _pending(client: httpx.AsyncClient, headers: dict[str, str]) -> int:
    """The badge on the app's Requests tab."""
    response = await client.get(f"{TASKS}/pending-count", headers=headers)
    assert response.status_code == 200, response.text
    count: int = response.json()["pending"]
    return count


async def _one_step(
    session: AsyncSession,
    review: Review,
    requester: Person,
    approvers: list[Person],
    amount: str | None = None,
) -> tuple[uuid.UUID, dict[uuid.UUID | None, uuid.UUID]]:
    """A committed instance in review, and its task ids by assignee. Ids only: a request's
    rollback expires the session's objects."""
    org = review.organization_id
    workflow = await published_workflow(session, org, [user_step(1, a) for a in approvers])
    instance = await review.submit(subject(org, requester, amount=amount), workflow)
    tasks = {assignee: task.id for assignee, task in (await review.pending(instance)).items()}
    await session.commit()
    return instance.id, tasks


def _delegation(
    org: uuid.UUID, delegator: Person, delegate: Person, **window: datetime
) -> ApprovalDelegation:
    now = datetime.now(UTC)
    return ApprovalDelegation(
        organization_id=org,
        delegator_user_id=delegator.user_id,
        delegate_user_id=delegate.user_id,
        starts_at=window.get("starts_at", now - timedelta(days=1)),
        ends_at=window.get("ends_at", now + timedelta(days=1)),
    )


async def test_the_inbox_lists_the_callers_tasks_with_their_request(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    grants: GrantTable,
    staff: Staff,
    review: Review,
    org_a: AccessRecords,
) -> None:
    org = org_a.organization_id
    requester, approver, other = [await staff.person() for _ in range(3)]
    instance_id, tasks = await _one_step(
        db_session, review, requester, [approver, other], amount="1500.50"
    )
    response = await client.get(
        TASKS, headers=caller(grants, org, approver).headers, params={"status": "pending"}
    )
    assert response.status_code == 200, response.text
    (item,) = response.json()["items"]
    assert item["id"] == str(tasks[approver.user_id])
    assert item["assignee"]["id"] == str(approver.user_id)
    assert item["on_behalf_of"] is None
    summary = item["instance"]
    assert summary["id"] == str(instance_id)
    assert summary["amount"] == {"amount": "1500.5000", "currency": "EGP"}
    assert summary["requester"]["id"] == str(requester.user_id)
    assert summary["workflow_name_en"] == "Synthetic workflow"
    assert await _pending(client, caller(grants, org, approver).headers) == 1
    # The requester sees nothing of their own request's tasks.
    own = caller(grants, org, requester).headers
    assert (await client.get(TASKS, headers=own)).json()["items"] == []
    assert await _pending(client, own) == 0


async def test_approving_moves_the_request_on(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    grants: GrantTable,
    staff: Staff,
    review: Review,
    hook_log: HookLog,
    org_a: AccessRecords,
) -> None:
    org = org_a.organization_id
    requester, approver = await staff.person(), await staff.person()
    _, tasks = await _one_step(db_session, review, requester, [approver])
    task_id = tasks[approver.user_id]
    url = f"{TASKS}/{task_id}/actions/approve"
    headers = caller(grants, org, approver).headers
    response = await client.post(url, headers=headers, json={"comment": "Synthetic: fine"})
    assert response.status_code == 200, response.text
    body = response.json()
    assert (body["status"], body["instance"]["status"]) == ("approved", "approved")
    assert [action["action"] for action in body["actions"]] == ["submit", "approve"]
    assert body["actions"][-1]["comment"] == "Synthetic: fine"
    assert hook_log.kinds == [Outcome.SUBMITTED, Outcome.APPROVED]
    again = await client.post(url, headers=headers, json={})
    assert error_code(again) == (409, "invalid_state_transition")
    statement = select(AuditEvent.action).where(AuditEvent.entity_id == task_id)
    assert set((await db_session.execute(statement)).scalars()) == {
        "approvals.workflow_task.created",
        "approvals.workflow_task.updated",
    }


async def test_reject_and_return_need_a_reason(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    grants: GrantTable,
    staff: Staff,
    review: Review,
    org_a: AccessRecords,
) -> None:
    org = org_a.organization_id
    requester, approver = await staff.person(), await staff.person()
    _, tasks = await _one_step(db_session, review, requester, [approver])
    headers = caller(grants, org, approver).headers
    for action in ("reject", "return"):
        url = f"{TASKS}/{tasks[approver.user_id]}/actions/{action}"
        response = await client.post(url, headers=headers, json={})
        assert error_code(response) == (422, "validation_error")
        assert field_errors(response) == {("comment", "required")}
    response = await client.post(
        f"{TASKS}/{tasks[approver.user_id]}/actions/return", headers=headers, json=REASON
    )
    assert response.json()["instance"]["status"] == "returned"


async def test_someone_elses_task_looks_missing(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    grants: GrantTable,
    staff: Staff,
    review: Review,
    org_a: AccessRecords,
    org_b: AccessRecords,
) -> None:
    org = org_a.organization_id
    requester, approver, stranger = [await staff.person() for _ in range(3)]
    _, tasks = await _one_step(db_session, review, requester, [approver])
    task_id = tasks[approver.user_id]
    for person, organization_id in (
        (stranger, org),
        (requester, org),
        (approver, org_b.organization_id),
    ):
        headers = caller(grants, organization_id, person).headers
        assert error_code(await client.get(f"{TASKS}/{task_id}", headers=headers)) == (
            404,
            "not_found",
        )
        response = await client.post(f"{TASKS}/{task_id}/actions/approve", headers=headers, json={})
        assert error_code(response) == (404, "not_found")


async def test_a_delegate_acts_on_the_delegators_behalf(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    grants: GrantTable,
    staff: Staff,
    review: Review,
    org_a: AccessRecords,
) -> None:
    org = org_a.organization_id
    requester, approver, delegate, later = [await staff.person() for _ in range(4)]
    _, tasks = await _one_step(db_session, review, requester, [approver])
    db_session.add(_delegation(org, approver, delegate))
    # A delegation that hasn't started, one that has ended, and one passed on, give nothing.
    now = datetime.now(UTC)
    db_session.add(_delegation(org, approver, later, starts_at=now + timedelta(days=1)))
    db_session.add(
        _delegation(
            org, approver, later, starts_at=now - timedelta(days=3), ends_at=now - timedelta(days=1)
        )
    )
    db_session.add(_delegation(org, delegate, later))
    await db_session.commit()
    headers = caller(grants, org, delegate).headers
    (item,) = (await client.get(TASKS, headers=headers)).json()["items"]
    assert item["on_behalf_of"]["id"] == str(approver.user_id)
    later_headers = caller(grants, org, later).headers
    assert (await client.get(TASKS, headers=later_headers)).json()["items"] == []
    assert [await _pending(client, each) for each in (headers, later_headers)] == [1, 0]
    task_id = tasks[approver.user_id]
    response = await client.post(f"{TASKS}/{task_id}/actions/approve", headers=headers, json={})
    assert response.status_code == 200, response.text
    # Decided tasks no longer wait.
    assert await _pending(client, headers) == 0
    decision = response.json()["actions"][-1]
    assert decision["actor"]["id"] == str(delegate.user_id)
    assert decision["on_behalf_of"]["id"] == str(approver.user_id)
    assert decision["target"] is None


async def test_the_requester_never_decides_even_as_a_delegate(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    grants: GrantTable,
    staff: Staff,
    review: Review,
    org_a: AccessRecords,
) -> None:
    org = org_a.organization_id
    requester, approver = await staff.person(), await staff.person()
    _, tasks = await _one_step(db_session, review, requester, [approver])
    db_session.add(_delegation(org, approver, requester))
    await db_session.commit()
    headers = caller(grants, org, requester).headers
    assert (await client.get(TASKS, headers=headers)).json()["items"] == []
    for action, body in (("approve", {}), ("reject", REASON), ("comment", REASON)):
        url = f"{TASKS}/{tasks[approver.user_id]}/actions/{action}"
        response = await client.post(url, headers=headers, json=body)
        assert error_code(response) == (403, "self_approval_forbidden")


async def test_a_task_is_delegated_to_an_eligible_approver_only(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    grants: GrantTable,
    staff: Staff,
    review: Review,
    org_a: AccessRecords,
) -> None:
    org = org_a.organization_id
    requester, approver, peer, colleague = [await staff.person() for _ in range(4)]
    _, tasks = await _one_step(db_session, review, requester, [approver, peer])
    task_id = tasks[approver.user_id]
    headers = caller(grants, org, approver).headers
    url = f"{TASKS}/{task_id}/actions/delegate"
    for target in (requester.user_id, peer.user_id, uuid.uuid7()):
        response = await client.post(url, headers=headers, json={"user_id": str(target)})
        assert error_code(response) == (422, "approvals.ineligible_approver")
        assert field_errors(response) == {("user_id", "invalid_reference")}
    response = await client.post(url, headers=headers, json={"user_id": str(colleague.user_id)})
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["assignee"]["id"] == str(colleague.user_id)
    assert body["delegated_from"]["id"] == str(approver.user_id)
    assert body["actions"][-1]["target"]["id"] == str(colleague.user_id)
    assert error_code(await client.get(f"{TASKS}/{task_id}", headers=headers)) == (404, "not_found")
    colleague_headers = caller(grants, org, colleague).headers
    approve = await client.post(
        f"{TASKS}/{task_id}/actions/approve", headers=colleague_headers, json={}
    )
    assert approve.status_code == 200, approve.text


async def test_a_comment_is_recorded_on_a_pending_task_only(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    grants: GrantTable,
    staff: Staff,
    review: Review,
    org_a: AccessRecords,
) -> None:
    org = org_a.organization_id
    requester, approver = await staff.person(), await staff.person()
    instance_id, tasks = await _one_step(db_session, review, requester, [approver])
    headers = caller(grants, org, approver).headers
    url = f"{TASKS}/{tasks[approver.user_id]}/actions"
    response = await client.post(f"{url}/comment", headers=headers, json=REASON)
    assert (response.json()["status"], response.json()["actions"][-1]["action"]) == (
        "pending",
        "comment",
    )
    await client.post(f"{url}/approve", headers=headers, json={})
    response = await client.post(f"{url}/comment", headers=headers, json=REASON)
    assert error_code(response) == (409, "invalid_state_transition")
    statement = select(WorkflowAction.action).where(
        WorkflowAction.workflow_instance_id == instance_id
    )
    assert sorted((await db_session.execute(statement)).scalars()) == [
        ActionType.APPROVE,
        ActionType.COMMENT,
        ActionType.SUBMIT,
    ]


async def test_an_administrator_assigns_a_task_nobody_could_be_given(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    grants: GrantTable,
    staff: Staff,
    review: Review,
    org_a: AccessRecords,
) -> None:
    org = org_a.organization_id
    requester, admin, approver = [await staff.person() for _ in range(3)]
    workflow = await published_workflow(db_session, org, [step(1, "direct_manager")])
    instance = await review.submit(subject(org, requester), workflow)
    (task,) = (await review.pending(instance)).values()
    task_id = task.id
    await db_session.commit()
    headers = caller(grants, org, admin, permissions.WORKFLOWS_MANAGE).headers
    (item,) = (await client.get(f"{TASKS}/unassigned", headers=headers)).json()["items"]
    assert (item["id"], item["assignee"]) == (str(task_id), None)
    url = f"{TASKS}/{task_id}/actions/reassign"
    refused = await client.post(url, headers=headers, json={"user_id": str(requester.user_id)})
    assert error_code(refused) == (422, "approvals.ineligible_approver")
    response = await client.post(url, headers=headers, json={"user_id": str(approver.user_id)})
    assert response.status_code == 200, response.text
    assert response.json()["assignee"]["id"] == str(approver.user_id)
    assert response.json()["delegated_from"] is None
    assert (await client.get(f"{TASKS}/unassigned", headers=headers)).json()["items"] == []
    approver_headers = caller(grants, org, approver).headers
    (mine,) = (await client.get(TASKS, headers=approver_headers)).json()["items"]
    assert mine["id"] == str(task_id)


async def test_a_retried_decision_is_answered_once(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    grants: GrantTable,
    staff: Staff,
    review: Review,
    org_a: AccessRecords,
) -> None:
    org = org_a.organization_id
    requester, approver = await staff.person(), await staff.person()
    instance_id, tasks = await _one_step(db_session, review, requester, [approver])
    headers = caller(grants, org, approver).headers | {"Idempotency-Key": str(uuid.uuid7())}
    url = f"{TASKS}/{tasks[approver.user_id]}/actions/approve"
    first = await client.post(url, headers=headers, json={})
    second = await client.post(url, headers=headers, json={})
    assert (first.status_code, second.status_code) == (200, 200)
    assert second.json() == first.json()
    statement = select(WorkflowAction.action).where(
        WorkflowAction.workflow_instance_id == instance_id
    )
    assert list((await db_session.execute(statement)).scalars()).count(ActionType.APPROVE) == 1


async def test_a_switched_off_module_refuses_its_endpoints(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    grants: GrantTable,
    staff: Staff,
    org_a: AccessRecords,
) -> None:
    org = org_a.organization_id
    await switch_module(db_session, org, "approvals", enabled=False)
    headers = caller(grants, org, await staff.person()).headers
    assert error_code(await client.get(TASKS, headers=headers)) == (403, "module_disabled")
