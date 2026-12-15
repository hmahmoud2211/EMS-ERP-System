"""Who holds a role where, for approval routing (`role_in_scope`, D-089). Never commits."""

import uuid
from collections.abc import Collection
from dataclasses import dataclass

from sqlalchemy import Select, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.access.enums import AssignmentScope
from app.modules.access.models import Role, RoleAssignment
from app.modules.access.repositories.assignments import active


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
