"""Who holds a role where, for approval routing (`role_in_scope`, D-089), and who holds a permission
over an organization, for telling its administrators (D-091). Never commits."""

import uuid
from collections.abc import Collection
from dataclasses import dataclass

from sqlalchemy import Select, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.access.enums import AssignmentScope
from app.modules.access.models import Permission, Role, RoleAssignment, RolePermission
from app.modules.access.repositories.assignments import active
from app.modules.users.interface import UserType
from app.shared.services.scope import DataScope


@dataclass(frozen=True)
class RoleHolder:
    user_id: uuid.UUID
    # The branch or department of the assignment; None for the whole organization.
    scope_id: uuid.UUID | None


def _role_ids(organization_id: uuid.UUID, role_code: str) -> Select[uuid.UUID]:
    """The organization's own role with the code, and the group-wide one."""
    return select(Role.id).where(
        Role.code == role_code,
        or_(Role.organization_id.is_(None), Role.organization_id == organization_id),
    )


async def role_holders(
    session: AsyncSession,
    organization_id: uuid.UUID,
    role_code: str,
    scope_type: AssignmentScope,
    scope_ids: Collection[uuid.UUID] = (),
) -> list[RoleHolder]:
    """The live assignments of the role in the organization at one kind of scope: over the whole
    organization, or for one of `scope_ids`."""
    statement = select(RoleAssignment.user_id, RoleAssignment.scope_id).where(
        RoleAssignment.organization_id == organization_id,
        RoleAssignment.role_id.in_(_role_ids(organization_id, role_code)),
        RoleAssignment.scope_type == scope_type,
        active(),
    )
    if scope_type is not AssignmentScope.ORGANIZATION:
        statement = statement.where(RoleAssignment.scope_id.in_(scope_ids))
    rows = await session.execute(statement.order_by(RoleAssignment.user_id))
    return [RoleHolder(row.user_id, row.scope_id) for row in rows]


async def role_exists(session: AsyncSession, organization_id: uuid.UUID, role_code: str) -> bool:
    statement = select(_role_ids(organization_id, role_code).exists())
    return bool((await session.execute(statement)).scalar_one())


async def staff_roles(session: AsyncSession, organization_id: uuid.UUID) -> list[Role]:
    """The roles people of the organization can hold, its own and the group-wide ones, by code."""
    statement = (
        select(Role)
        .where(
            Role.user_type == UserType.INTERNAL,
            or_(Role.organization_id.is_(None), Role.organization_id == organization_id),
        )
        .order_by(Role.code)
    )
    return list((await session.execute(statement)).scalars())


async def permission_holders(
    session: AsyncSession, organization_id: uuid.UUID, permission: str
) -> list[uuid.UUID]:
    """Who holds the permission over the whole organization through an assignment there.

    It leaves out the `employee` role, which every employee holds without an assignment, and the
    administrators of other organizations whose grant reaches every one.
    """
    statement = _assigned(organization_id, permission).where(
        RolePermission.data_scope.in_((DataScope.ORGANIZATION, DataScope.ALL)),
        RoleAssignment.scope_type == AssignmentScope.ORGANIZATION,
    )
    return list((await session.execute(statement)).scalars())


async def permission_holders_among(
    session: AsyncSession,
    organization_id: uuid.UUID,
    permission: str,
    user_ids: Collection[uuid.UUID],
) -> list[uuid.UUID]:
    """Those of the accounts who hold the permission there through an assignment, over whatever it
    reaches: who to tell in a department, for one (D-111)."""
    if not user_ids:
        return []
    statement = _assigned(organization_id, permission).where(RoleAssignment.user_id.in_(user_ids))
    return list((await session.execute(statement)).scalars())


def _assigned(organization_id: uuid.UUID, permission: str) -> Select[uuid.UUID]:
    return (
        select(RoleAssignment.user_id)
        .join(RolePermission, RolePermission.role_id == RoleAssignment.role_id)
        .join(Permission, Permission.id == RolePermission.permission_id)
        .where(
            Permission.code == permission,
            Permission.deprecated_at.is_(None),
            RoleAssignment.organization_id == organization_id,
            active(),
        )
        .distinct()
        .order_by(RoleAssignment.user_id)
    )
