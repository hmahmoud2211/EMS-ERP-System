"""`effective_access` grants exactly what the resolver grants, permission by permission (D-074).

The bootstrap lists a user's permissions with `effective_access`; every route checks its own with
the resolver. Each case compares the two over the whole permission catalogue.
"""

import uuid
from datetime import UTC, datetime
from typing import Any

import pytest
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, ErrorCode
from app.core.security import Principal
from app.main import build_registry
from app.modules.access.enums import AssignmentScope
from app.modules.access.interface import acting_organization_ids, effective_access
from app.modules.access.services.resolver import AccessResolver
from app.modules.access.tests.factories import AccessFactories, AccessRecords, assign
from app.modules.access.tests.layout import Layout
from app.modules.users.interface import User
from app.shared.registries import ModuleRegistry
from app.shared.services.membership import Memberships
from app.shared.services.scope import DataScope

VIEW = "employees.view"
DIRECTORY = "employees.directory.view"
USERS = "users.view"
ORGANIZATIONS = "organizations.view"


@pytest.fixture
def registry() -> ModuleRegistry:
    return build_registry()


async def resolved(
    session: AsyncSession, registry: ModuleRegistry, user_id: uuid.UUID, organization_id: uuid.UUID
) -> dict[str, DataScope]:
    """What the resolver grants, asked one permission at a time."""
    resolver = AccessResolver(registry)
    principal = Principal(user_id=user_id)
    held: dict[str, DataScope] = {}
    for code in registry.permissions:
        grant = await resolver(session, principal, organization_id, code)
        if grant is not None:
            held[code] = grant.scope
    return held


async def assert_parity(
    session: AsyncSession, registry: ModuleRegistry, user_id: uuid.UUID, organization_id: uuid.UUID
) -> dict[str, DataScope]:
    effective = await effective_access(session, registry, user_id, organization_id)
    assert not effective.mfa_enrollment_required
    assert effective.permissions == await resolved(session, registry, user_id, organization_id)
    return effective.permissions


async def give(
    session: AsyncSession,
    factories: AccessFactories,
    user_id: uuid.UUID,
    organization_id: uuid.UUID,
    grants: dict[str, DataScope],
    *,
    group_wide: bool = False,
    **assignment: Any,
) -> None:
    """A new role granting `grants`, assigned in the organization. The role is the organization's
    own, or group-wide like a template."""
    role_owner = None if group_wide else organization_id
    role = await factories.roles.custom(session, role_owner, grants)
    await assign(session, user_id, role.id, organization_id, **assignment)
    await session.commit()


async def test_an_employee_holds_the_employee_template(
    db_session: AsyncSession, registry: ModuleRegistry, layout: Layout
) -> None:
    held = await assert_parity(db_session, registry, layout.user_id, layout.organization_id)
    assert held == {
        DIRECTORY: DataScope.ORGANIZATION,
        ORGANIZATIONS: DataScope.ORGANIZATION,
        "approvals.tasks.act": DataScope.ORGANIZATION,
        "approvals.requests.create": DataScope.ORGANIZATION,
        "documents.view": DataScope.ORGANIZATION,
        "calendar.view": DataScope.ORGANIZATION,
        "communication.announcements.view": DataScope.ORGANIZATION,
        # Those they manage or are a member of (D-135).
        "projects.view": DataScope.PROJECT,
    }


async def test_narrow_and_capped_assignments_match(
    db_session: AsyncSession, registry: ModuleRegistry, factories: AccessFactories, layout: Layout
) -> None:
    organization_id = layout.organization_id
    await give(
        db_session,
        factories,
        layout.user_id,
        organization_id,
        {VIEW: DataScope.TEAM, USERS: DataScope.DEPARTMENT},
    )
    await give(
        db_session,
        factories,
        layout.user_id,
        organization_id,
        {VIEW: DataScope.ORGANIZATION, "access.roles.view": DataScope.ORGANIZATION},
        scope_type=AssignmentScope.DEPARTMENT,
        scope_id=layout.sub_id,
    )
    await give(
        db_session,
        factories,
        layout.user_id,
        organization_id,
        {"employees.update": DataScope.ALL},
        scope_type=AssignmentScope.BRANCH,
        scope_id=layout.branch2_id,
    )
    held = await assert_parity(db_session, registry, layout.user_id, organization_id)
    assert {VIEW, USERS, "access.roles.view", "employees.update"} <= held.keys()


async def test_a_role_over_one_project_matches(
    db_session: AsyncSession, registry: ModuleRegistry, factories: AccessFactories, layout: Layout
) -> None:
    """Capped at the project; a narrower scope, such as one's own records, stays as it is."""
    await give(
        db_session,
        factories,
        layout.user_id,
        layout.organization_id,
        {"projects.update": DataScope.ORGANIZATION, USERS: DataScope.OWN},
        scope_type=AssignmentScope.PROJECT,
        scope_id=uuid.uuid7(),
    )
    held = await assert_parity(db_session, registry, layout.user_id, layout.organization_id)
    assert (held["projects.update"], held[USERS]) == (DataScope.PROJECT, DataScope.OWN)


async def test_scopes_with_nothing_to_anchor_to_match(
    db_session: AsyncSession, registry: ModuleRegistry, factories: AccessFactories, layout: Layout
) -> None:
    """The stranger has no employee record: team scope reaches nothing, own scope the account."""
    grants = {VIEW: DataScope.TEAM, USERS: DataScope.OWN}
    await give(db_session, factories, layout.stranger_id, layout.organization_id, grants)
    held = await assert_parity(db_session, registry, layout.stranger_id, layout.organization_id)
    assert held == {USERS: DataScope.OWN}


async def test_a_group_wide_grant_reaches_organizations_that_exist(
    db_session: AsyncSession,
    registry: ModuleRegistry,
    factories: AccessFactories,
    layout: Layout,
    org_b: AccessRecords,
) -> None:
    grants = {VIEW: DataScope.ALL, USERS: DataScope.ORGANIZATION}
    stranger, organization_id = layout.stranger_id, layout.organization_id
    await give(db_session, factories, stranger, organization_id, grants, group_wide=True)
    in_b = await assert_parity(db_session, registry, layout.stranger_id, org_b.organization_id)
    assert in_b == {VIEW: DataScope.ALL}
    assert await assert_parity(db_session, registry, layout.stranger_id, uuid.uuid7()) == {}


async def test_inactive_assignments_match(
    db_session: AsyncSession, registry: ModuleRegistry, factories: AccessFactories, layout: Layout
) -> None:
    grants = {VIEW: DataScope.ORGANIZATION}
    stranger, organization_id = layout.stranger_id, layout.organization_id
    revoked_at = datetime.now(UTC)
    await give(db_session, factories, stranger, organization_id, grants, revoked_at=revoked_at)
    assert await assert_parity(db_session, registry, stranger, organization_id) == {}


async def test_a_role_requiring_mfa_withholds_everything_until_enrolment(
    db_session: AsyncSession, registry: ModuleRegistry, factories: AccessFactories, layout: Layout
) -> None:
    organization_id = layout.organization_id
    role = await factories.roles.custom(
        db_session, organization_id, {VIEW: DataScope.ORGANIZATION}, requires_mfa=True
    )
    await assign(db_session, layout.user_id, role.id, organization_id)
    await db_session.commit()

    effective = await effective_access(db_session, registry, layout.user_id, organization_id)
    assert effective.mfa_enrollment_required
    assert effective.permissions == {}
    with pytest.raises(AppError) as refused:
        await AccessResolver(registry)(
            db_session, Principal(user_id=layout.user_id), organization_id, DIRECTORY
        )
    assert refused.value.code == ErrorCode.MFA_ENROLLMENT_REQUIRED

    enrolled = update(User).where(User.id == layout.user_id).values(mfa_enabled=True)
    await db_session.execute(enrolled)
    await db_session.commit()
    held = await assert_parity(db_session, registry, layout.user_id, organization_id)
    assert held[VIEW] is DataScope.ORGANIZATION


async def test_acting_organizations(
    db_session: AsyncSession,
    registry: ModuleRegistry,
    factories: AccessFactories,
    layout: Layout,
    org_b: AccessRecords,
) -> None:
    """Members act in their organizations; a holder of an `all` grant in every one (None)."""
    memberships = Memberships(tuple(registry.membership_queries), registry.placement_provider)
    me = await acting_organization_ids(db_session, memberships, layout.user_id)
    assert me == frozenset({layout.organization_id})
    nowhere = await acting_organization_ids(db_session, memberships, layout.stranger_id)
    assert nowhere == frozenset()

    await give(
        db_session,
        factories,
        layout.stranger_id,
        org_b.organization_id,
        {USERS: DataScope.ALL},
        group_wide=True,
    )
    assert await acting_organization_ids(db_session, memberships, layout.stranger_id) is None
