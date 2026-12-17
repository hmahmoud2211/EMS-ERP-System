"""`permission_holders`: whom to tell what an organization's administrators must handle (D-091), and
`permission_holders_among`: the same of a department (D-111)."""

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.access.enums import AssignmentScope
from app.modules.access.interface import permission_holders, permission_holders_among
from app.modules.access.models import Permission
from app.modules.access.tests.factories import AccessFactories, AccessRecords, assign
from app.shared.services.scope import DataScope

PERMISSION = "users.suspend"


async def test_live_organization_wide_grants_only(
    db_session: AsyncSession,
    factories: AccessFactories,
    org_a: AccessRecords,
    org_b: AccessRecords,
) -> None:
    organization_id = org_a.organization_id

    async def holder(
        scope: DataScope = DataScope.ORGANIZATION,
        permission: str = PERMISSION,
        organization: uuid.UUID = organization_id,
        kind: AssignmentScope = AssignmentScope.ORGANIZATION,
        scope_id: uuid.UUID | None = None,
        **assignment: object,
    ) -> uuid.UUID:
        role = await factories.roles.custom(db_session, organization, {permission: scope})
        user = await factories.users.create(db_session)
        await assign(db_session, user.id, role.id, organization, kind, scope_id, **assignment)
        return user.id

    today = datetime.now(UTC).date()
    everywhere = await holder(DataScope.ALL)
    here = await holder()
    await holder(DataScope.BRANCH)
    await holder(permission="users.view")
    await holder(organization=org_b.organization_id)
    await holder(kind=AssignmentScope.BRANCH, scope_id=org_a.branch_id)
    await holder(revoked_at=datetime.now(UTC))
    await holder(valid_until=today - timedelta(days=2))
    # A second role with it doesn't repeat the user.
    second = await factories.roles.custom(
        db_session, organization_id, {PERMISSION: DataScope.ORGANIZATION}
    )
    await assign(db_session, here, second.id, organization_id)

    found = await permission_holders(db_session, organization_id, PERMISSION)
    assert found == sorted([everywhere, here])

    await db_session.execute(
        update(Permission)
        .where(Permission.code == PERMISSION)
        .values(deprecated_at=datetime.now(UTC))
    )
    assert await permission_holders(db_session, organization_id, PERMISSION) == []


async def test_those_of_a_department_who_hold_it_there(
    db_session: AsyncSession,
    factories: AccessFactories,
    org_a: AccessRecords,
    org_b: AccessRecords,
) -> None:
    """Over whatever it reaches, as long as the assignment is live and the organization's."""
    here, there = org_a.organization_id, org_b.organization_id

    async def holder(
        scope: DataScope,
        permission: str = PERMISSION,
        organization: uuid.UUID = here,
        revoked_at: datetime | None = None,
    ) -> uuid.UUID:
        role = await factories.roles.custom(db_session, organization, {permission: scope})
        user = await factories.users.create(db_session)
        await assign(db_session, user.id, role.id, organization, revoked_at=revoked_at)
        return user.id

    narrow, wide = await holder(DataScope.DEPARTMENT), await holder(DataScope.ORGANIZATION)
    others = [
        await holder(DataScope.DEPARTMENT, "users.view"),
        await holder(DataScope.DEPARTMENT, organization=there),
        await holder(DataScope.DEPARTMENT, revoked_at=datetime.now(UTC)),
        (await factories.users.create(db_session)).id,
    ]
    unasked = await holder(DataScope.DEPARTMENT)
    among = [narrow, wide, *others]
    found = await permission_holders_among(db_session, here, PERMISSION, among)
    assert found == sorted([narrow, wide])
    assert unasked not in found
    assert await permission_holders_among(db_session, here, PERMISSION, []) == []
