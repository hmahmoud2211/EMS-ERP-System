"""Memberships (D-072): which accounts an organization's administrators and narrow grants reach.

An account belongs to an organization while it has a current employee record or a live role
assignment there. These tests install `users`, `employees`, and `access` together, so both kinds of
membership are real.
"""

import uuid
from dataclasses import dataclass

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.access.tests.endpoints import ASSIGNMENTS
from app.modules.access.tests.factories import AccessFactories, AccessRecords, assign
from app.modules.employees.tests.api import link_account
from app.modules.users.tests.conftest import ALL_PERMISSIONS as ALL_USERS_PERMISSIONS
from app.modules.users.tests.endpoints import USERS, new_account
from app.shared.services.scope import DataScope
from tests.support.access import Caller, GrantTable, caller_with
from tests.support.api import error_code


@dataclass(frozen=True)
class Accounts:
    """`employee`: linked to org A's employee. `assigned`: org A's role holder (no employee).
    `shared`: assigned in A and B. `foreign`: B's role holder. `loner`: a member of nothing."""

    employee: uuid.UUID
    assigned: uuid.UUID
    shared: uuid.UUID
    foreign: uuid.UUID
    loner: uuid.UUID


@pytest.fixture
async def accounts(
    db_session: AsyncSession,
    factories: AccessFactories,
    org_a: AccessRecords,
    org_b: AccessRecords,
) -> Accounts:
    employee, shared, loner = (
        user.id for user in await factories.users.create_batch(db_session, 3)
    )
    records = Accounts(employee, org_a.user_id, shared, org_b.user_id, loner)
    await link_account(db_session, org_a.employee_id, records.employee)
    for organization in (org_a, org_b):
        await assign(db_session, records.shared, organization.role_id, organization.organization_id)
    await db_session.commit()
    return records


async def listed(client: httpx.AsyncClient, caller: Caller, url: str) -> set[uuid.UUID]:
    response = await client.get(url, headers=caller.headers, params={"limit": 100})
    assert response.status_code == 200, response.text
    return {uuid.UUID(item["id"]) for item in response.json()["items"]}


async def test_an_organization_admin_sees_only_its_members(
    client: httpx.AsyncClient, grants: GrantTable, org_a: AccessRecords, accounts: Accounts
) -> None:
    admin = caller_with(grants, org_a.organization_id, *ALL_USERS_PERMISSIONS)
    members = {accounts.employee, accounts.assigned, accounts.shared}
    assert await listed(client, admin, USERS) == members
    for outsider in (accounts.foreign, accounts.loner):
        response = await client.get(f"{USERS}/{outsider}", headers=admin.headers)
        assert error_code(response) == (404, "not_found")


async def test_a_group_wide_admin_sees_every_account(
    client: httpx.AsyncClient, grants: GrantTable, org_a: AccessRecords, accounts: Accounts
) -> None:
    admin = caller_with(grants, org_a.organization_id, *ALL_USERS_PERMISSIONS, scope=DataScope.ALL)
    every = {accounts.employee, accounts.assigned, accounts.shared, accounts.foreign}
    assert every | {accounts.loner} <= await listed(client, admin, USERS)


async def test_an_account_shared_with_another_organization_needs_a_group_wide_admin(
    client: httpx.AsyncClient, grants: GrantTable, org_a: AccessRecords, accounts: Accounts
) -> None:
    """One organization's administrator can't lock another organization's member out (D-072)."""
    admin = caller_with(grants, org_a.organization_id, *ALL_USERS_PERMISSIONS)
    url = f"{USERS}/{accounts.shared}"
    assert (await client.get(url, headers=admin.headers)).status_code == 200
    changes = {"version": 1, "phone": None}
    refused = await client.patch(url, headers=admin.headers, json=changes)
    assert error_code(refused) == (403, "permission_denied")
    suspend = {"version": 1, "reason": "Synthetic reason"}
    refused = await client.post(f"{url}/actions/suspend", headers=admin.headers, json=suspend)
    assert error_code(refused) == (403, "permission_denied")

    own = await client.patch(f"{USERS}/{accounts.assigned}", headers=admin.headers, json=changes)
    assert own.status_code == 200, own.text
    group = caller_with(grants, org_a.organization_id, *ALL_USERS_PERMISSIONS, scope=DataScope.ALL)
    assert (await client.patch(url, headers=group.headers, json=changes)).status_code == 200


async def test_an_organization_admin_creates_accounts_that_join_by_assignment(
    client: httpx.AsyncClient, grants: GrantTable, org_a: AccessRecords
) -> None:
    """A new account belongs nowhere until it is linked to an employee or given a role."""
    admin = caller_with(grants, org_a.organization_id, *ALL_USERS_PERMISSIONS)
    created = await client.post(USERS, headers=admin.headers, json=new_account())
    assert created.status_code == 201, created.text
    user_id = created.json()["id"]
    assert error_code(await client.get(f"{USERS}/{user_id}", headers=admin.headers)) == (
        404,
        "not_found",
    )
    granter = caller_with(grants, org_a.organization_id, "access.assignments.manage")
    body = {"user_id": user_id, "role_id": str(org_a.role_id)}
    assert (await client.post(ASSIGNMENTS, headers=granter.headers, json=body)).status_code == 201
    assert (await client.get(f"{USERS}/{user_id}", headers=admin.headers)).status_code == 200


@dataclass(frozen=True)
class Department:
    """`me` and `peer` are employees of org A's department, `outsider` of another one."""

    me: uuid.UUID
    peer: uuid.UUID
    outsider: uuid.UUID
    peer_assignment: uuid.UUID


@pytest.fixture
async def department(
    db_session: AsyncSession, factories: AccessFactories, org_a: AccessRecords
) -> Department:
    users = await factories.users.create_batch(db_session, 3)
    me_id, peer_id, outsider_id = (user.id for user in users)
    employees = factories.employees
    await employees.placed_in(db_session, org_a, user_id=me_id)
    await link_account(db_session, org_a.employee_id, peer_id)
    elsewhere = await factories.departments.create(
        db_session, organization_id=org_a.organization_id, branch_id=org_a.branch_id
    )
    await employees.create(
        db_session,
        organization_id=org_a.organization_id,
        branch_id=org_a.branch_id,
        department_id=elsewhere.id,
        user_id=outsider_id,
    )
    peer_assignment = await assign(db_session, peer_id, org_a.role_id, org_a.organization_id)
    await assign(db_session, outsider_id, org_a.role_id, org_a.organization_id)
    await db_session.commit()
    return Department(me_id, peer_id, outsider_id, peer_assignment)


async def _grant_me(
    session: AsyncSession, factories: AccessFactories, org: AccessRecords, me: uuid.UUID
) -> uuid.UUID:
    """A department-scoped role to view accounts and assignments, assigned to `me`."""
    scope = DataScope.DEPARTMENT
    grants = {"users.view": scope, "access.assignments.view": scope}
    role = await factories.roles.custom(session, org.organization_id, grants)
    assignment_id = await assign(session, me, role.id, org.organization_id)
    await session.commit()
    return assignment_id


async def test_a_department_grant_reaches_the_departments_accounts_and_assignments(
    resolving_client: httpx.AsyncClient,
    db_session: AsyncSession,
    factories: AccessFactories,
    org_a: AccessRecords,
    department: Department,
) -> None:
    mine = await _grant_me(db_session, factories, org_a, department.me)
    caller = Caller(department.me, org_a.organization_id)
    assert await listed(resolving_client, caller, USERS) == {department.me, department.peer}
    assert await listed(resolving_client, caller, ASSIGNMENTS) == {
        mine,
        department.peer_assignment,
    }
    hidden = await resolving_client.get(f"{USERS}/{department.outsider}", headers=caller.headers)
    assert error_code(hidden) == (404, "not_found")
