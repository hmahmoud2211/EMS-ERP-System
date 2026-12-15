"""Approvals over HTTP: `/workflow-instances`, for oversight, scoped by the requester (D-089), and
one approval for the people in it (D-096)."""

from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.access.tests.factories import AccessFactories, AccessRecords, assign, template_id
from app.modules.approvals import permissions
from app.modules.approvals.enums import ActionType
from app.modules.approvals.models import ApprovalDelegation
from app.modules.approvals.tests.support import (
    HookLog,
    Person,
    Review,
    Staff,
    caller,
    extend_with,
    published_workflow,
    subject,
    user_step,
)
from app.shared.services.scope import DataScope
from tests.support.access import Caller, GrantTable
from tests.support.api import error_code
from tests.support.http import access_client

INSTANCES = "/api/v1/workflow-instances"


async def _submitted(
    session: AsyncSession, review: Review, requester: Person, approver: Person
) -> str:
    org = review.organization_id
    workflow = await published_workflow(session, org, [user_step(1, approver)])
    instance = await review.submit(subject(org, requester, amount="250"), workflow)
    await session.commit()
    return str(instance.id)


async def test_lists_and_reads_the_organizations_requests(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    grants: GrantTable,
    staff: Staff,
    review: Review,
    org_a: AccessRecords,
) -> None:
    org = org_a.organization_id
    requester, approver, viewer = [await staff.person() for _ in range(3)]
    first = await _submitted(db_session, review, requester, approver)
    workflow = await published_workflow(
        db_session, org, [user_step(1, approver)], cancellable_in_review=True
    )
    second = await review.submit(subject(org, requester), workflow)
    await review.decide(second, approver, ActionType.REJECT, "Synthetic reason")
    second_id = str(second.id)
    await db_session.commit()
    headers = caller(grants, org, viewer, permissions.REQUESTS_VIEW).headers
    listed = (await client.get(INSTANCES, headers=headers)).json()["items"]
    assert [item["id"] for item in listed] == [second_id, first]
    assert [item["cancellable_in_review"] for item in listed] == [True, False]
    params = {"status": "in_review"}
    in_review = (await client.get(INSTANCES, headers=headers, params=params)).json()["items"]
    assert [item["id"] for item in in_review] == [first]
    response = await client.get(f"{INSTANCES}/{second_id}", headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "rejected"
    assert [task["status"] for task in body["tasks"]] == ["rejected"]
    assert [action["action"] for action in body["actions"]] == ["submit", "reject"]
    assert body["actions"][-1]["comment"] == "Synthetic reason"


async def test_another_organizations_request_looks_missing(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    grants: GrantTable,
    staff: Staff,
    review: Review,
    org_b: AccessRecords,
) -> None:
    """Also to its own approver, while they work in their other organization."""
    requester, approver = await staff.person(), await staff.person()
    instance_id = await _submitted(db_session, review, requester, approver)
    await assign(db_session, approver.user_id, org_b.role_id, org_b.organization_id)
    await db_session.commit()
    viewer = caller(grants, org_b.organization_id, approver, permissions.REQUESTS_VIEW)
    response = await client.get(f"{INSTANCES}/{instance_id}", headers=viewer.headers)
    assert error_code(response) == (404, "not_found")
    assert (await client.get(INSTANCES, headers=viewer.headers)).json()["items"] == []


async def test_the_people_in_an_approval_read_it_without_a_permission(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    grants: GrantTable,
    staff: Staff,
    review: Review,
    org_a: AccessRecords,
) -> None:
    """Its requester reads why it was returned, and whom it waits for; so does its preparer, and
    its approvers, also by delegation, once it is over. Nobody else, not even who approves
    another request, and not in the list."""
    org = org_a.organization_id
    requester, preparer, first, second, delegate, other = [await staff.person() for _ in range(6)]
    workflow = await published_workflow(
        db_session, org, [user_step(1, first), user_step(1, second)]
    )
    about = subject(org, requester, prepared_by=preparer)
    instance = await review.submit(about, workflow)
    await review.decide(instance, first, ActionType.RETURN, "Synthetic reason")
    now = datetime.now(UTC)
    db_session.add(
        ApprovalDelegation(
            organization_id=org,
            delegator_user_id=second.user_id,
            delegate_user_id=delegate.user_id,
            starts_at=now - timedelta(days=1),
            ends_at=now + timedelta(days=1),
        )
    )
    url = f"{INSTANCES}/{instance.id}"
    await _submitted(db_session, review, requester, other)
    for person in (requester, preparer, first, second, delegate):
        headers = caller(grants, org, person).headers
        response = await client.get(url, headers=headers)
        assert response.status_code == 200, response.text
        returned = response.json()["actions"][-1]
        assert (returned["action"], returned["comment"]) == ("return", "Synthetic reason")
        assert returned["actor"]["id"] == str(first.user_id)
        assert error_code(await client.get(INSTANCES, headers=headers)) == (
            403,
            "permission_denied",
        )
    headers = caller(grants, org, other).headers
    assert error_code(await client.get(url, headers=headers)) == (404, "not_found")


async def test_a_narrow_grant_adds_to_ones_own_approvals(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    grants: GrantTable,
    staff: Staff,
    review: Review,
    org_a: AccessRecords,
) -> None:
    """Here the grant reaches nobody: the approver still reads what they decide."""
    org = org_a.organization_id
    requester, approver, other = [await staff.person() for _ in range(3)]
    instance_id = await _submitted(db_session, review, requester, approver)
    for person, status in ((approver, 200), (other, 404)):
        grants.grant(person.user_id, org, permissions.REQUESTS_VIEW, scope=DataScope.OWN)
        headers = Caller(person.user_id, org).headers
        response = await client.get(f"{INSTANCES}/{instance_id}", headers=headers)
        assert response.status_code == status, response.text


@pytest.fixture
async def real_client(
    settings: Settings, db_session: AsyncSession, hook_log: HookLog
) -> AsyncIterator[httpx.AsyncClient]:
    """Grants from role assignments in the database, so a narrow scope has a real reach."""
    async with access_client(settings, db_session, extend_with(hook_log)) as test_client:
        yield test_client


async def test_a_department_grant_sees_its_departments_requests(
    real_client: httpx.AsyncClient,
    db_session: AsyncSession,
    factories: AccessFactories,
    staff: Staff,
    review: Review,
    org_a: AccessRecords,
) -> None:
    org = org_a.organization_id
    sub = await staff.department()
    manager, approver = await staff.person(), await staff.person()
    inside = await staff.person(department_id=sub)
    root = await factories.departments.create(db_session, organization_id=org)
    outside = await staff.person(department_id=root.id)
    role = await template_id(db_session, "department_manager")
    await assign(db_session, manager.user_id, role, org)
    seen = await _submitted(db_session, review, inside, approver)
    hidden = await _submitted(db_session, review, outside, approver)
    headers = Caller(manager.user_id, org).headers
    listed = (await real_client.get(INSTANCES, headers=headers)).json()["items"]
    assert [item["id"] for item in listed] == [seen]
    response = await real_client.get(f"{INSTANCES}/{hidden}", headers=headers)
    assert error_code(response) == (404, "not_found")
