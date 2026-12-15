"""Access set up outside the API, for the command-line tools (P1-15, D-075).

Only a super admin may grant administration roles (SoD-06), so the first super admin can't be made
through the assignment service: the bootstrap command grants the system role here. The synthetic
seed looks templates up by code and finds the role assignments it already made.
"""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.access.enums import AssignmentScope
from app.modules.access.models import Role, RoleAssignment
from app.modules.access.repositories.assignments import active
from app.shared.models.audit import SecurityEventType
from app.shared.services.audit import record_security_event


async def system_role_holders(session: AsyncSession) -> list[uuid.UUID]:
    """Every account with a live assignment of the system role (`super_admin`)."""
    statement = (
        select(RoleAssignment.user_id)
        .join(Role, Role.id == RoleAssignment.role_id)
        .where(Role.is_system, active())
        .distinct()
    )
    return list((await session.execute(statement)).scalars())


async def grant_system_role(
    session: AsyncSession, user_id: uuid.UUID, organization_id: uuid.UUID
) -> None:
    """Assigns the system role over the organization, records the security event, and commits."""
    role = (await session.execute(select(Role).where(Role.is_system))).scalar_one()
    assignment = RoleAssignment(
        id=uuid.uuid7(),
        user_id=user_id,
        role_id=role.id,
        organization_id=organization_id,
        scope_type=AssignmentScope.ORGANIZATION,
    )
    session.add(assignment)
    await session.flush()
    record_security_event(
        session,
        SecurityEventType.ROLE_ASSIGNED,
        user_id=user_id,
        organization_id=organization_id,
        details={"assignment_id": assignment.id, "role_id": role.id, "role_code": role.code},
    )
    await session.commit()


async def template_role_id(session: AsyncSession, code: str) -> uuid.UUID | None:
    """The group-wide role (a template or the system role) with this code."""
    statement = select(Role.id).where(Role.organization_id.is_(None), Role.code == code)
    return (await session.execute(statement)).scalar_one_or_none()


async def live_assignment_exists(
    session: AsyncSession,
    user_id: uuid.UUID,
    role_id: uuid.UUID,
    organization_id: uuid.UUID,
    scope_id: uuid.UUID | None,
) -> bool:
    """Whether the user already holds the role there, over the same place."""
    statement = select(
        select(RoleAssignment.id)
        .where(
            RoleAssignment.user_id == user_id,
            RoleAssignment.role_id == role_id,
            RoleAssignment.organization_id == organization_id,
            RoleAssignment.scope_id.is_(None)
            if scope_id is None
            else RoleAssignment.scope_id == scope_id,
            active(),
        )
        .exists()
    )
    return bool((await session.execute(statement)).scalar_one())
