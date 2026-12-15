"""The queries behind the permission resolver, one round trip each (PERMISSIONS §1, D-072)."""

import uuid
from dataclasses import dataclass

from sqlalchemy import Subquery, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.access.enums import EMPLOYEE, AssignmentScope
from app.modules.access.models import Permission, Role, RoleAssignment, RolePermission, User
from app.modules.access.repositories.assignments import active
from app.modules.organizations.interface import Department, Organization
from app.shared.services.scope import DataScope


@dataclass(frozen=True)
class AssignedGrant:
    """One live assignment of the user, and the scope its role grants the permission with."""

    organization_id: uuid.UUID
    scope_type: AssignmentScope
    scope_id: uuid.UUID | None
    requires_mfa: bool
    data_scope: DataScope | None  # None: the role doesn't grant the permission.


@dataclass(frozen=True)
class TemplateGrant:
    requires_mfa: bool
    data_scope: DataScope | None


@dataclass(frozen=True)
class AllGrants:
    """Every current permission the user's live assignments grant, by code, for the bootstrap, and
    the organizations they are assigned in."""

    by_permission: dict[str, list[AssignedGrant]]
    requires_mfa: bool
    organization_ids: frozenset[uuid.UUID]


@dataclass(frozen=True)
class TemplateGrants:
    requires_mfa: bool
    scopes: dict[str, DataScope]


def _granting(permission: str | None = None) -> Subquery:
    """`(role_id, code, data_scope)` of every role that grants a current permission, or this one."""
    statement = (
        select(RolePermission.role_id, Permission.code, RolePermission.data_scope)
        .join(Permission, Permission.id == RolePermission.permission_id)
        .where(Permission.deprecated_at.is_(None))
    )
    if permission is not None:
        statement = statement.where(Permission.code == permission)
    return statement.subquery("granting")


async def assigned_grants(
    session: AsyncSession, user_id: uuid.UUID, permission: str
) -> list[AssignedGrant]:
    """Every live assignment of the user, in any organization, whether or not it grants it."""
    granting = _granting(permission)
    statement = (
        select(
            RoleAssignment.organization_id,
            RoleAssignment.scope_type,
            RoleAssignment.scope_id,
            Role.requires_mfa,
            granting.c.data_scope,
        )
        .join(Role, Role.id == RoleAssignment.role_id)
        .outerjoin(granting, granting.c.role_id == Role.id)
        .where(RoleAssignment.user_id == user_id, active())
    )
    rows = await session.execute(statement)
    return [
        AssignedGrant(
            organization_id,
            AssignmentScope(scope_type),
            scope_id,
            requires_mfa,
            DataScope(data_scope) if data_scope is not None else None,
        )
        for organization_id, scope_type, scope_id, requires_mfa, data_scope in rows
    ]


async def employee_grant(session: AsyncSession, permission: str) -> TemplateGrant | None:
    """What the group-wide `employee` role, which every employee holds, says of the permission."""
    granting = _granting(permission)
    statement = (
        select(Role.requires_mfa, granting.c.data_scope)
        .outerjoin(granting, granting.c.role_id == Role.id)
        .where(Role.organization_id.is_(None), Role.code == EMPLOYEE)
    )
    row = (await session.execute(statement)).one_or_none()
    if row is None:
        return None
    requires_mfa, data_scope = row
    return TemplateGrant(requires_mfa, DataScope(data_scope) if data_scope is not None else None)


async def all_assigned_grants(session: AsyncSession, user_id: uuid.UUID) -> AllGrants:
    """`assigned_grants` for every permission at once."""
    granting = _granting()
    statement = (
        select(
            RoleAssignment.organization_id,
            RoleAssignment.scope_type,
            RoleAssignment.scope_id,
            Role.requires_mfa,
            granting.c.code,
            granting.c.data_scope,
        )
        .join(Role, Role.id == RoleAssignment.role_id)
        .outerjoin(granting, granting.c.role_id == Role.id)
        .where(RoleAssignment.user_id == user_id, active())
    )
    by_permission: dict[str, list[AssignedGrant]] = {}
    requires_mfa = False
    organization_ids: set[uuid.UUID] = set()
    for organization_id, scope_type, scope_id, role_mfa, code, data_scope in await session.execute(
        statement
    ):
        requires_mfa = requires_mfa or role_mfa
        organization_ids.add(organization_id)
        if code is not None:
            grant = AssignedGrant(
                organization_id,
                AssignmentScope(scope_type),
                scope_id,
                role_mfa,
                DataScope(data_scope),
            )
            by_permission.setdefault(code, []).append(grant)
    return AllGrants(by_permission, requires_mfa, frozenset(organization_ids))


async def employee_grants(session: AsyncSession) -> TemplateGrants | None:
    """`employee_grant` for every permission at once."""
    granting = _granting()
    statement = (
        select(Role.requires_mfa, granting.c.code, granting.c.data_scope)
        .outerjoin(granting, granting.c.role_id == Role.id)
        .where(Role.organization_id.is_(None), Role.code == EMPLOYEE)
    )
    rows = list(await session.execute(statement))
    if not rows:
        return None
    scopes = {code: DataScope(scope) for _, code, scope in rows if code is not None}
    return TemplateGrants(rows[0][0], scopes)


async def group_wide_holder(session: AsyncSession, user_id: uuid.UUID) -> bool:
    """Whether a live organization-wide assignment grants anything at `all`, which reaches every
    organization."""
    granting = _granting()
    statement = select(
        select(RoleAssignment.id)
        .join(granting, granting.c.role_id == RoleAssignment.role_id)
        .where(
            RoleAssignment.user_id == user_id,
            RoleAssignment.scope_type == AssignmentScope.ORGANIZATION,
            granting.c.data_scope == DataScope.ALL,
            active(),
        )
        .exists()
    )
    return bool((await session.execute(statement)).scalar_one())


async def mfa_enabled(session: AsyncSession, user_id: uuid.UUID) -> bool:
    statement = select(User.mfa_enabled).where(User.id == user_id)
    return bool((await session.execute(statement)).scalar_one_or_none())


async def department_path(
    session: AsyncSession, organization_id: uuid.UUID, department_id: uuid.UUID
) -> str | None:
    statement = select(Department.path).where(
        Department.organization_id == organization_id, Department.id == department_id
    )
    return (await session.execute(statement)).scalar_one_or_none()


async def organization_exists(session: AsyncSession, organization_id: uuid.UUID) -> bool:
    statement = select(select(Organization.id).where(Organization.id == organization_id).exists())
    return bool((await session.execute(statement)).scalar_one())
