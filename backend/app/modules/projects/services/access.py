"""Who sees and changes which projects (D-135, PERMISSIONS §3).

A narrow grant reaches the projects somebody works on, those whose manager it covers, and those of
its departments and branches. Whoever looks after the contract also sees its project, but doesn't
change it by that. What the caller can't see is `404`; what they see but may not change is `403`.
"""

import uuid

from sqlalchemy import ColumnElement, false, or_, select, true
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, ErrorCode
from app.core.permissions import Caller
from app.modules.contracts.interface import owned_among
from app.modules.organizations.interface import Department
from app.modules.projects import permissions
from app.modules.projects.enums import OVER
from app.modules.projects.exceptions import ProjectError, project_error
from app.modules.projects.models import Project, ProjectMember
from app.shared.registries import ModuleRegistry
from app.shared.repositories.records import RecordRepository
from app.shared.services.coverage import covers
from app.shared.services.query import ListQuery, Page, paginate
from app.shared.services.records import found
from app.shared.services.scope import OrgScope
from app.shared.services.versioning import ensure_version


class ProjectDesk:
    """The caller's projects, for the module's services."""

    def __init__(self, session: AsyncSession, registry: ModuleRegistry, caller: Caller) -> None:
        self.session = session
        self.registry = registry
        self.caller = caller
        self.organization_id = organization_id = caller.organization_id
        self.user_id = caller.principal.user_id
        self.projects = RecordRepository(session, Project, organization_id)
        self.members = RecordRepository(session, ProjectMember, organization_id)

    async def reached(self, permission: str) -> ColumnElement[bool]:
        """Those the caller's grant of the permission covers."""
        grant = await self.caller.grant_for(permission)
        if grant is None:
            return false()
        reach = OrgScope(self.organization_id, grant.scope, grant.reach).narrow_reach
        if reach is None:
            return true()
        departments = select(Department.id).where(
            Department.organization_id == self.organization_id,
            reach.in_departments(Department.path),
        )
        within = [
            await covers(self.registry, self.caller, permission, Project.manager_user_id),
            reach.among_projects(Project.id),
            reach.in_branches(Project.branch_id),
            Project.department_id.in_(departments),
        ]
        if permission == permissions.VIEW:
            within.append(owned_among(self.organization_id, reach, Project.contract_id))
        return or_(*within)

    async def page(self, query: ListQuery) -> Page[Project]:
        statement = self.projects.scoped(await self.reached(permissions.VIEW))
        return await paginate(self.session, statement, query)

    async def seen(self, project_id: uuid.UUID) -> Project | None:
        return await self.projects.one(
            Project.id == project_id, await self.reached(permissions.VIEW)
        )

    async def to_read(self, project_id: uuid.UUID) -> Project:
        return found(await self.seen(project_id))

    async def may(self, permission: str, project_id: uuid.UUID) -> bool:
        return await self.projects.any(Project.id == project_id, await self.reached(permission))

    async def to_change(
        self, project_id: uuid.UUID, permission: str, version: int | None = None
    ) -> Project:
        """Locked, and still at the version the caller read."""
        await self.to_read(project_id)
        project = found(await self.projects.get(project_id, lock=True))
        if not await self.may(permission, project_id):
            raise AppError(ErrorCode.PERMISSION_DENIED)
        if version is not None:
            ensure_version(project.version, version)
        return project


def check_not_over(project: Project) -> None:
    """`409 projects.project_over` for one closed or cancelled."""
    if project.status in OVER:
        raise project_error(ProjectError.PROJECT_OVER)
