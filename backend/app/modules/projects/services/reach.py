"""The projects somebody works on, for the `project` data scope (PERMISSIONS §3, D-135): those they
manage, and those their employee record is a member of. A role assigned over one project reaches
that one, whoever works on it (D-139)."""

import uuid

from sqlalchemy import select, union
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.employees.interface import employees_with_account
from app.modules.projects.enums import OVER
from app.modules.projects.models import Project, ProjectMember


async def projects_of(
    session: AsyncSession, organization_id: uuid.UUID, user_id: uuid.UUID
) -> frozenset[uuid.UUID]:
    managed = select(Project.id).where(
        Project.organization_id == organization_id, Project.manager_user_id == user_id
    )
    member_of = select(ProjectMember.project_id).where(
        ProjectMember.organization_id == organization_id,
        ProjectMember.employee_id.in_(employees_with_account(organization_id, user_id)),
    )
    return frozenset((await session.execute(union(managed, member_of))).scalars())


async def project_goes_on(
    session: AsyncSession, organization_id: uuid.UUID, project_id: uuid.UUID
) -> bool | None:
    """None if the organization has no such project."""
    statement = select(Project.status).where(
        Project.organization_id == organization_id, Project.id == project_id
    )
    status = (await session.execute(statement)).scalar_one_or_none()
    return None if status is None else status not in OVER
