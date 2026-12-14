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


def _granting(permission: str) -> Subquery:
    """`(role_id, data_scope)` of every role that grants a current permission."""
    return (
        select(RolePermission.role_id, RolePermission.data_scope)
        .join(Permission, Permission.id == RolePermission.permission_id)
        .where(Permission.code == permission, Permission.deprecated_at.is_(None))
        .subquery("granting")
    )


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
