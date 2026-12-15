"""Who gets a task: the built-in resolvers, eligibility, and separation of duties (D-089).

A step that finds nobody eligible gets one unassigned task, for an administrator to assign.
"""

import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.access.interface import AssignmentScope
from app.modules.access.tests.factories import AccessFactories, AccessRecords, assign
from app.modules.approvals.events import TASK_ASSIGNED
from app.modules.approvals.tests.support import (
    Person,
    Review,
    Staff,
    published_workflow,
    step,
    subject,
)
from app.modules.employees.tests.factories import suspend
from app.modules.users.interface import UserStatus, UserType
from app.shared.models.outbox import OutboxEvent


async def _approvers(
    review: Review,
    requester: Person,
    resolver: str,
    config: dict[str, Any] | None = None,
    prepared_by: Person | None = None,
) -> set[uuid.UUID | None]:
    """The assignees of the pending tasks of a one-step workflow with this resolver."""
    org = review.organization_id
    workflow = await published_workflow(review.session, org, [step(1, resolver, config)])
    record = subject(org, requester, prepared_by=prepared_by)
    return set(await review.pending(await review.submit(record, workflow)))


def _user(person: Person) -> dict[str, str]:
    return {"user_id": str(person.user_id)}


async def test_direct_manager_and_manager_level(staff: Staff, review: Review) -> None:
    top = await staff.person()
    middle = await staff.person(manager=top)
    requester = await staff.person(manager=middle)
    assert await _approvers(review, requester, "direct_manager") == {middle.user_id}
    assert await _approvers(review, requester, "manager_level", {"level": 1}) == {middle.user_id}
    assert await _approvers(review, requester, "manager_level", {"level": 2}) == {top.user_id}
    assert await _approvers(review, requester, "manager_level", {"level": 3}) == {None}


async def test_a_manager_who_has_left_is_nobody(
    db_session: AsyncSession, staff: Staff, review: Review
) -> None:
    manager = await staff.person()
    requester = await staff.person(manager=manager)
    await suspend(db_session, manager.employee_id)
    assert await _approvers(review, requester, "direct_manager") == {None}


async def test_someone_with_no_employee_record_has_no_manager(
    db_session: AsyncSession, factories: AccessFactories, review: Review
) -> None:
    user = await factories.users.create(db_session)
    requester = Person(user.id, uuid.uuid7())
    assert await _approvers(review, requester, "direct_manager") == {None}
    assert await _approvers(review, requester, "department_head") == {None}


async def test_department_head_looks_up_past_the_requester(
    staff: Staff, review: Review, org_a: AccessRecords
) -> None:
    top_head = await staff.person(head=True)
    sub = await staff.department()
    sub_head = await staff.person(department_id=sub, head=True)
    member = await staff.person(department_id=sub)
    assert await _approvers(review, member, "department_head") == {sub_head.user_id}
    # The head's own request goes to the head of the department above.
    assert await _approvers(review, sub_head, "department_head") == {top_head.user_id}
    leaf = await staff.department(sub)
    deep = await staff.person(department_id=leaf)
    assert await _approvers(review, deep, "department_head") == {sub_head.user_id}
    assert org_a.department_id != sub


async def test_department_head_without_one_is_nobody(staff: Staff, review: Review) -> None:
    requester = await staff.person()
    assert await _approvers(review, requester, "department_head") == {None}


async def test_role_in_scope_prefers_the_nearest_holders(
    db_session: AsyncSession,
    factories: AccessFactories,
    staff: Staff,
    review: Review,
    org_a: AccessRecords,
) -> None:
    org = org_a.organization_id
    role = await factories.roles.custom(db_session, org, {})
    sub = await staff.department()
    requester = await staff.person(department_id=sub)
    everywhere, in_branch, in_top, in_sub = [await staff.person() for _ in range(4)]
    await assign(db_session, everywhere.user_id, role.id, org)
    await assign(
        db_session, in_branch.user_id, role.id, org, AssignmentScope.BRANCH, org_a.branch_id
    )
    await assign(
        db_session, in_top.user_id, role.id, org, AssignmentScope.DEPARTMENT, org_a.department_id
    )
    by = {"role": role.code}
    assert await _approvers(review, requester, "role_in_scope", by) == {everywhere.user_id}
    branch = by | {"scope": "branch"}
    assert await _approvers(review, requester, "role_in_scope", branch) == {in_branch.user_id}
    department = by | {"scope": "department"}
    assert await _approvers(review, requester, "role_in_scope", department) == {in_top.user_id}
    await assign(db_session, in_sub.user_id, role.id, org, AssignmentScope.DEPARTMENT, sub)
    assert await _approvers(review, requester, "role_in_scope", department) == {in_sub.user_id}
    # With no holder in the requester's departments, the organization's holders approve.
    root = await factories.departments.create(db_session, organization_id=org)
    other = await staff.person(department_id=root.id)
    assert await _approvers(review, other, "role_in_scope", department) == {everywhere.user_id}


async def test_role_in_scope_finds_only_live_holders(
    db_session: AsyncSession,
    factories: AccessFactories,
    staff: Staff,
    review: Review,
    org_a: AccessRecords,
) -> None:
    org = org_a.organization_id
    requester, holder = await staff.person(), await staff.person()
    custom = await factories.roles.custom(db_session, org, {})
    assert await _approvers(review, requester, "role_in_scope", {"role": custom.code}) == {None}
    await assign(db_session, holder.user_id, custom.id, org)
    assert await _approvers(review, requester, "role_in_scope", {"role": custom.code}) == {
        holder.user_id
    }


async def test_the_requester_and_the_preparer_never_approve(
    db_session: AsyncSession, staff: Staff, review: Review
) -> None:
    requester, preparer = await staff.person(), await staff.person()
    assert await _approvers(review, requester, "specific_user", _user(requester)) == {None}
    found = await _approvers(review, requester, "specific_user", _user(preparer), preparer)
    assert found == {None}
    # A manager who prepared their report's request can't approve it either.
    report = await staff.person(manager=preparer)
    assert await _approvers(review, report, "direct_manager", prepared_by=preparer) == {None}


async def test_only_active_internal_members_approve(
    db_session: AsyncSession,
    factories: AccessFactories,
    staff: Staff,
    review: Review,
    org_b: AccessRecords,
) -> None:
    requester = await staff.person()
    suspended = await staff.person(status=UserStatus.SUSPENDED)
    external = await staff.person(user_type=UserType.EXTERNAL_CUSTOMER)
    outsider = await factories.users.create(db_session)
    other = await Staff(db_session, factories, org_b).person()
    for person in (suspended, external, Person(outsider.id, uuid.uuid7()), other):
        assert await _approvers(review, requester, "specific_user", _user(person)) == {None}
    member = await staff.person()
    assert await _approvers(review, requester, "specific_user", _user(member)) == {member.user_id}


async def test_a_stored_configuration_that_no_longer_fits_finds_nobody(
    review: Review, staff: Staff
) -> None:
    requester = await staff.person()
    assert await _approvers(review, requester, "specific_user", {"user": "x"}) == {None}
    assert await _approvers(review, requester, "hr.uninstalled_resolver") == {None}


async def test_an_unassigned_task_is_announced_to_nobody(
    db_session: AsyncSession, staff: Staff, review: Review, org_a: AccessRecords
) -> None:
    requester = await staff.person()
    assert await _approvers(review, requester, "direct_manager") == {None}
    statement = select(func.count()).where(
        OutboxEvent.organization_id == org_a.organization_id,
        OutboxEvent.event_type == TASK_ASSIGNED.name,
    )
    assert await db_session.scalar(statement) == 0
