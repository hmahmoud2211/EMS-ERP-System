"""The real resolver: grants from role assignments, templates, and placements (PERMISSIONS §1, §3).

What a grant reaches is observed through `GET /employees`, which filters by the caller's reach.
"""

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pytest
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.main import build_registry
from app.modules.access.enums import AssignmentScope
from app.modules.access.services.sync import sync_permissions
from app.modules.access.tests.factories import AccessFactories, AccessRecords, assign, template_id
from app.modules.employees.tests.api import set_status
from app.modules.organizations.interface import Department
from app.modules.users.interface import User
from app.shared.services.scope import DataScope
from tests.support.access import Caller
from tests.support.api import error_code

EMPLOYEES = "/api/v1/employees"
DIRECTORY = "/api/v1/employee-directory"
VIEW = "employees.view"


@dataclass(frozen=True)
class Layout:
    """Organization A. Its first branch holds department D (`e1`) and D's sub-department S, where
    `me` works with `e_sub`. A second branch holds department D2, with `e2` and `report`, who
    reports to `me`. `user_id` is `me`'s account; `stranger_id` is an account with no employee."""

    records: AccessRecords
    sub_id: uuid.UUID
    branch2_id: uuid.UUID
    department2_id: uuid.UUID
    me: uuid.UUID
    e_sub: uuid.UUID
    e2: uuid.UUID
    report: uuid.UUID
    user_id: uuid.UUID
    stranger_id: uuid.UUID

    @property
    def organization_id(self) -> uuid.UUID:
        return self.records.organization_id

    @property
    def everyone(self) -> set[uuid.UUID]:
        return {self.records.employee_id, self.me, self.e_sub, self.e2, self.report}


@pytest.fixture
async def layout(
    db_session: AsyncSession, factories: AccessFactories, org_a: AccessRecords
) -> Layout:
    organization_id, branch_id = org_a.organization_id, org_a.branch_id
    employees, users = factories.employees, factories.users
    parent = await db_session.get(Department, org_a.department_id)
    sub = await factories.departments.create(db_session, parent=parent, branch_id=branch_id)
    branch2 = await factories.branches.create(db_session, organization_id=organization_id)
    department2 = await factories.departments.create(
        db_session, organization_id=organization_id, branch_id=branch2.id
    )
    user, stranger = await users.create(db_session), await users.create(db_session)
    at_sub = {"organization_id": organization_id, "branch_id": branch_id, "department_id": sub.id}
    at_d2 = {
        "organization_id": organization_id,
        "branch_id": branch2.id,
        "department_id": department2.id,
    }
    me = await employees.create(db_session, user_id=user.id, **at_sub)
    e_sub = await employees.create(db_session, **at_sub)
    e2 = await employees.create(db_session, **at_d2)
    report = await employees.create(db_session, manager_employee_id=me.id, **at_d2)
    layout = Layout(
        org_a,
        sub.id,
        branch2.id,
        department2.id,
        me.id,
        e_sub.id,
        e2.id,
        report.id,
        user.id,
        stranger.id,
    )
    await db_session.commit()
    return layout


async def visible(
    client: httpx.AsyncClient, user_id: uuid.UUID, organization_id: uuid.UUID
) -> set[uuid.UUID]:
    response = await client.get(
        EMPLOYEES, headers=Caller(user_id, organization_id).headers, params={"limit": 100}
    )
    assert response.status_code == 200, response.text
    return {uuid.UUID(item["id"]) for item in response.json()["items"]}


async def grant(
    session: AsyncSession,
    factories: AccessFactories,
    layout: Layout,
    user_id: uuid.UUID,
    scope: DataScope,
    *,
    organization_id: uuid.UUID | None = None,
    **assignment: Any,
) -> None:
    """Assigns the user a new custom role of organization A with `employees.view` at `scope`."""
    role = await factories.roles.custom(session, layout.organization_id, {VIEW: scope})
    target = organization_id or layout.organization_id
    await assign(session, user_id, role.id, target, **assignment)
    await session.commit()


async def test_an_organization_role_reaches_its_organization_only(
    resolving_client: httpx.AsyncClient,
    db_session: AsyncSession,
    factories: AccessFactories,
    layout: Layout,
    org_b: AccessRecords,
) -> None:
    await grant(db_session, factories, layout, layout.stranger_id, DataScope.ORGANIZATION)
    assert await visible(resolving_client, layout.stranger_id, layout.organization_id) == (
        layout.everyone
    )
    elsewhere = Caller(layout.stranger_id, org_b.organization_id)
    response = await resolving_client.get(EMPLOYEES, headers=elsewhere.headers)
    assert error_code(response) == (403, "permission_denied")


async def test_no_assignment_and_no_employment_grant_nothing(
    resolving_client: httpx.AsyncClient, layout: Layout
) -> None:
    caller = Caller(layout.stranger_id, layout.organization_id)
    for url in (EMPLOYEES, DIRECTORY):
        response = await resolving_client.get(url, headers=caller.headers)
        assert error_code(response) == (403, "permission_denied")


@pytest.mark.parametrize(
    ("scope", "expected"),
    [
        (DataScope.OWN, {"me"}),
        (DataScope.TEAM, {"me", "report"}),
        (DataScope.DEPARTMENT, {"me", "e_sub"}),
        (DataScope.BRANCH, {"me", "e_sub", "e1"}),
    ],
)
async def test_narrow_scopes_follow_the_callers_placement(
    resolving_client: httpx.AsyncClient,
    db_session: AsyncSession,
    factories: AccessFactories,
    layout: Layout,
    scope: DataScope,
    expected: set[str],
) -> None:
    await grant(db_session, factories, layout, layout.user_id, scope)
    names = {"e1": layout.records.employee_id} | {
        name: getattr(layout, name) for name in ("me", "report", "e_sub")
    }
    assert await visible(resolving_client, layout.user_id, layout.organization_id) == {
        names[name] for name in expected
    }


@pytest.mark.parametrize("scope", [DataScope.TEAM, DataScope.DEPARTMENT, DataScope.BRANCH])
async def test_a_scope_with_nothing_to_anchor_to_is_no_grant(
    resolving_client: httpx.AsyncClient,
    db_session: AsyncSession,
    factories: AccessFactories,
    layout: Layout,
    scope: DataScope,
) -> None:
    """Someone with no employee record has no team, department, or branch to reach."""
    await grant(db_session, factories, layout, layout.stranger_id, scope)
    caller = Caller(layout.stranger_id, layout.organization_id)
    response = await resolving_client.get(EMPLOYEES, headers=caller.headers)
    assert error_code(response) == (403, "permission_denied")


async def test_own_scope_without_an_employee_record_covers_only_the_account(
    resolving_client: httpx.AsyncClient,
    db_session: AsyncSession,
    factories: AccessFactories,
    layout: Layout,
) -> None:
    await grant(db_session, factories, layout, layout.stranger_id, DataScope.OWN)
    assert await visible(resolving_client, layout.stranger_id, layout.organization_id) == set()


async def test_a_department_assignment_caps_the_role_at_that_subtree(
    resolving_client: httpx.AsyncClient, db_session: AsyncSession, layout: Layout
) -> None:
    """`department_manager` assigned to D sees D and S, though the manager works nowhere."""
    role_id = await template_id(db_session, "department_manager")
    await assign(
        db_session,
        layout.stranger_id,
        role_id,
        layout.organization_id,
        AssignmentScope.DEPARTMENT,
        layout.records.department_id,
    )
    await db_session.commit()
    assert await visible(resolving_client, layout.stranger_id, layout.organization_id) == {
        layout.records.employee_id,
        layout.me,
        layout.e_sub,
    }


async def test_a_branch_assignment_caps_an_organization_wide_role(
    resolving_client: httpx.AsyncClient,
    db_session: AsyncSession,
    factories: AccessFactories,
    layout: Layout,
) -> None:
    await grant(
        db_session,
        factories,
        layout,
        layout.stranger_id,
        DataScope.ORGANIZATION,
        scope_type=AssignmentScope.BRANCH,
        scope_id=layout.branch2_id,
    )
    assert await visible(resolving_client, layout.stranger_id, layout.organization_id) == {
        layout.e2,
        layout.report,
    }


async def test_a_role_narrower_than_its_assignment_follows_the_placement(
    resolving_client: httpx.AsyncClient,
    db_session: AsyncSession,
    factories: AccessFactories,
    layout: Layout,
) -> None:
    """A department-scoped role assigned to a whole branch still reaches only `me`'s department."""
    await grant(
        db_session,
        factories,
        layout,
        layout.user_id,
        DataScope.DEPARTMENT,
        scope_type=AssignmentScope.BRANCH,
        scope_id=layout.records.branch_id,
    )
    assert await visible(resolving_client, layout.user_id, layout.organization_id) == {
        layout.me,
        layout.e_sub,
    }


async def test_narrow_grants_add_up_and_the_widest_wins(
    resolving_client: httpx.AsyncClient,
    db_session: AsyncSession,
    factories: AccessFactories,
    layout: Layout,
) -> None:
    await grant(db_session, factories, layout, layout.user_id, DataScope.OWN)
    await grant(db_session, factories, layout, layout.user_id, DataScope.TEAM)
    await grant(
        db_session,
        factories,
        layout,
        layout.user_id,
        DataScope.ORGANIZATION,
        scope_type=AssignmentScope.BRANCH,
        scope_id=layout.branch2_id,
    )
    assert await visible(resolving_client, layout.user_id, layout.organization_id) == {
        layout.me,
        layout.report,
        layout.e2,
    }
    await grant(db_session, factories, layout, layout.user_id, DataScope.ORGANIZATION)
    assert await visible(resolving_client, layout.user_id, layout.organization_id) == (
        layout.everyone
    )


@pytest.mark.parametrize(
    ("status", "allowed"),
    [("active", True), ("suspended", True), ("left", False)],
)
async def test_current_employees_hold_the_employee_template(
    resolving_client: httpx.AsyncClient,
    db_session: AsyncSession,
    layout: Layout,
    org_b: AccessRecords,
    status: str,
    allowed: bool,
) -> None:
    """Without any assignment: the directory (the template's grant) but not the records."""
    left_on = datetime.now(UTC).date() if status == "left" else None
    await set_status(db_session, layout.me, status, left_on)
    caller = Caller(layout.user_id, layout.organization_id)
    directory = await resolving_client.get(DIRECTORY, headers=caller.headers)
    assert directory.status_code == (200 if allowed else 403)
    records = await resolving_client.get(EMPLOYEES, headers=caller.headers)
    assert error_code(records) == (403, "permission_denied")
    elsewhere = Caller(layout.user_id, org_b.organization_id)
    other = await resolving_client.get(DIRECTORY, headers=elsewhere.headers)
    assert error_code(other) == (403, "permission_denied")


async def test_an_all_grant_reaches_every_organization(
    resolving_client: httpx.AsyncClient,
    db_session: AsyncSession,
    factories: AccessFactories,
    layout: Layout,
    org_b: AccessRecords,
) -> None:
    """A group-wide role granting `all` reaches organizations the holder has no assignment in, as
    long as they exist. Assigned to a branch, it stays in that branch."""
    group_role = await factories.roles.custom(db_session, None, {VIEW: DataScope.ALL})
    await assign(db_session, layout.stranger_id, group_role.id, layout.organization_id)
    capped = await factories.users.create(db_session)
    await assign(
        db_session,
        capped.id,
        group_role.id,
        layout.organization_id,
        AssignmentScope.BRANCH,
        layout.branch2_id,
    )
    capped_id = capped.id
    await db_session.commit()

    in_b = await visible(resolving_client, layout.stranger_id, org_b.organization_id)
    assert in_b == {org_b.employee_id}
    nowhere = Caller(layout.stranger_id, uuid.uuid7())
    response = await resolving_client.get(EMPLOYEES, headers=nowhere.headers)
    assert error_code(response) == (403, "permission_denied")

    assert await visible(resolving_client, capped_id, layout.organization_id) == {
        layout.e2,
        layout.report,
    }
    response = await resolving_client.get(
        EMPLOYEES, headers=Caller(capped_id, org_b.organization_id).headers
    )
    assert error_code(response) == (403, "permission_denied")


def _today() -> datetime:
    return datetime.now(UTC)


INACTIVE: dict[str, Callable[[], dict[str, Any]]] = {
    "revoked": lambda: {"revoked_at": _today()},
    "expired": lambda: {"valid_until": (_today() - timedelta(days=1)).date()},
    "not_yet_valid": lambda: {"valid_from": (_today() + timedelta(days=1)).date()},
}


@pytest.mark.parametrize("case", INACTIVE)
async def test_inactive_assignments_grant_nothing(
    resolving_client: httpx.AsyncClient,
    db_session: AsyncSession,
    factories: AccessFactories,
    layout: Layout,
    case: str,
) -> None:
    await grant(
        db_session,
        factories,
        layout,
        layout.stranger_id,
        DataScope.ORGANIZATION,
        **INACTIVE[case](),
    )
    response = await resolving_client.get(
        EMPLOYEES, headers=Caller(layout.stranger_id, layout.organization_id).headers
    )
    assert error_code(response) == (403, "permission_denied")


async def test_validity_dates_are_inclusive(
    resolving_client: httpx.AsyncClient,
    db_session: AsyncSession,
    factories: AccessFactories,
    layout: Layout,
) -> None:
    today = _today().date()
    await grant(
        db_session,
        factories,
        layout,
        layout.stranger_id,
        DataScope.ORGANIZATION,
        valid_from=today,
        valid_until=today,
    )
    assert await visible(resolving_client, layout.stranger_id, layout.organization_id) == (
        layout.everyone
    )


async def test_a_deprecated_permission_grants_nothing(
    resolving_client: httpx.AsyncClient,
    db_session: AsyncSession,
    factories: AccessFactories,
    layout: Layout,
) -> None:
    await grant(db_session, factories, layout, layout.stranger_id, DataScope.ORGANIZATION)
    definitions = dict(build_registry().permissions)
    del definitions[VIEW]
    await sync_permissions(db_session, definitions)
    response = await resolving_client.get(
        EMPLOYEES, headers=Caller(layout.stranger_id, layout.organization_id).headers
    )
    assert error_code(response) == (403, "permission_denied")


async def test_a_role_requiring_mfa_blocks_every_permission_until_enrolment(
    resolving_client: httpx.AsyncClient,
    db_session: AsyncSession,
    factories: AccessFactories,
    layout: Layout,
) -> None:
    """Even what the employee template grants, until the holder turns MFA on (SECURITY §3.7)."""
    role = await factories.roles.custom(
        db_session, layout.organization_id, {VIEW: DataScope.ORGANIZATION}, requires_mfa=True
    )
    await assign(db_session, layout.user_id, role.id, layout.organization_id)
    await db_session.commit()
    caller = Caller(layout.user_id, layout.organization_id)
    for url in (EMPLOYEES, DIRECTORY):
        response = await resolving_client.get(url, headers=caller.headers)
        assert error_code(response) == (403, "mfa_enrollment_required")

    await db_session.execute(update(User).where(User.id == layout.user_id).values(mfa_enabled=True))
    await db_session.commit()
    for url in (EMPLOYEES, DIRECTORY):
        assert (await resolving_client.get(url, headers=caller.headers)).status_code == 200
