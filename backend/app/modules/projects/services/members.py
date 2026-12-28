"""Who works on a project (D-135). A member sees it where their role reads projects at the `project`
scope, as every employee's does."""

import uuid
from typing import Final

from sqlalchemy import func, select

from app.modules.employees.interface import EmployeeSummary, active_employee_ids, employee_summaries
from app.modules.projects import permissions
from app.modules.projects.events import MEMBER_ADDED, MemberAdded
from app.modules.projects.exceptions import ProjectError, project_error
from app.modules.projects.models import Project, ProjectMember
from app.modules.projects.models.projects import MAX_MEMBERS
from app.modules.projects.repositories.planning import has_unfinished_tasks
from app.modules.projects.schemas.members import (
    ProjectMemberAdd,
    ProjectMemberRead,
    ProjectMembers,
    ProjectMemberUpdate,
)
from app.modules.projects.services.access import ProjectDesk, check_not_over
from app.modules.projects.services.checks import invalid
from app.shared.services.outbox import emit
from app.shared.services.records import found
from app.shared.services.versioning import ensure_version

_ORDER: Final = (ProjectMember.created_at, ProjectMember.id)


class MemberService:
    """Changes wait for each other on the project's row, so nobody is added twice."""

    def __init__(self, desk: ProjectDesk) -> None:
        self.desk = desk
        self.session = desk.session

    async def list(self, project_id: uuid.UUID) -> ProjectMembers:
        project = await self.desk.to_read(project_id)
        return await self._members(project)

    async def add(self, project_id: uuid.UUID, payload: ProjectMemberAdd) -> ProjectMembers:
        desk = self.desk
        project = await self._changing(project_id)
        employee_id = payload.employee_id
        if not await active_employee_ids(self.session, desk.organization_id, {employee_id}):
            raise invalid("employee_id")
        members = await desk.members.all(ProjectMember.project_id == project.id)
        if any(each.employee_id == employee_id for each in members):
            raise project_error(ProjectError.ALREADY_MEMBER)
        if len(members) >= MAX_MEMBERS:
            raise project_error(ProjectError.TEAM_FULL)
        self.session.add(
            ProjectMember(
                id=uuid.uuid7(),
                organization_id=desk.organization_id,
                project_id=project.id,
                employee_id=employee_id,
                role=payload.role,
            )
        )
        await emit(
            self.session,
            MEMBER_ADDED,
            MemberAdded(project_id=project.id, employee_id=employee_id, added_by_id=desk.user_id),
            aggregate_id=project.id,
            organization_id=desk.organization_id,
        )
        await self.session.commit()
        return await self._members(project)

    async def update(
        self, project_id: uuid.UUID, member_id: uuid.UUID, payload: ProjectMemberUpdate
    ) -> ProjectMembers:
        project = await self._changing(project_id)
        member = await self._member(project, member_id)
        ensure_version(member.version, payload.version)
        if "role" in payload.model_fields_set:
            member.role = payload.role
        await self.session.commit()
        return await self._members(project)

    async def remove(self, project_id: uuid.UUID, member_id: uuid.UUID) -> ProjectMembers:
        project = await self._changing(project_id)
        member = await self._member(project, member_id)
        if await has_unfinished_tasks(self.session, project, member.employee_id):
            raise project_error(ProjectError.MEMBER_HAS_TASKS)
        await self.session.delete(member)
        await self.session.commit()
        return await self._members(project)

    async def _changing(self, project_id: uuid.UUID) -> Project:
        project = await self.desk.to_change(project_id, permissions.MEMBERS_MANAGE)
        check_not_over(project)
        return project

    async def _member(self, project: Project, member_id: uuid.UUID) -> ProjectMember:
        return found(
            await self.desk.members.one(
                ProjectMember.id == member_id, ProjectMember.project_id == project.id
            )
        )

    async def _members(self, project: Project) -> ProjectMembers:
        members = await self.desk.members.all(
            ProjectMember.project_id == project.id, order_by=_ORDER
        )
        employees: dict[uuid.UUID, EmployeeSummary] = await employee_summaries(
            self.session, self.desk.organization_id, {each.employee_id for each in members}
        )
        return ProjectMembers(
            items=[
                ProjectMemberRead(
                    id=each.id,
                    employee=employees[each.employee_id],
                    role=each.role,
                    version=each.version,
                    created_at=each.created_at,
                )
                for each in members
            ]
        )


async def member_count(desk: ProjectDesk, project_id: uuid.UUID) -> int:
    statement = (
        select(func.count())
        .select_from(ProjectMember)
        .where(
            ProjectMember.organization_id == desk.organization_id,
            ProjectMember.project_id == project_id,
        )
    )
    return (await desk.session.execute(statement)).scalar_one()
