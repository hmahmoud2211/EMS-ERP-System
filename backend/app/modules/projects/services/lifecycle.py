"""What becomes of a project (D-135, BUSINESS_WORKFLOWS §9). The days are when it happened: never in
the future, nor before what they follow. One that is over leaves the ledger's choices."""

import uuid

from app.modules.projects import permissions
from app.modules.projects.enums import PROJECT as MACHINE
from app.modules.projects.enums import ProjectStatus
from app.modules.projects.models import Project
from app.modules.projects.schemas.projects import ProjectCancel, ProjectHold, ProjectOnDay
from app.modules.projects.services.access import ProjectDesk
from app.modules.projects.services.checks import day_of
from app.modules.projects.services.ledger import follow_account
from app.shared.schemas.base import ActionRequest


class ProjectLifecycle:
    def __init__(self, desk: ProjectDesk) -> None:
        self.desk = desk
        self.session = desk.session

    async def start(self, project_id: uuid.UUID, payload: ProjectOnDay) -> Project:
        project, status = await self._moving(project_id, payload, "start")
        project.started_on = day_of(payload.on)
        return await self._moved(project, status)

    async def hold(self, project_id: uuid.UUID, payload: ProjectHold) -> Project:
        project, status = await self._moving(project_id, payload, "hold")
        project.status_reason = payload.reason
        return await self._moved(project, status)

    async def resume(self, project_id: uuid.UUID, payload: ActionRequest) -> Project:
        project, status = await self._moving(project_id, payload, "resume")
        project.status_reason = None
        return await self._moved(project, status)

    async def complete(self, project_id: uuid.UUID, payload: ProjectOnDay) -> Project:
        project, status = await self._moving(project_id, payload, "complete")
        project.completed_on = day_of(payload.on, project.started_on)
        project.completion_percent = 100
        return await self._moved(project, status)

    async def close(self, project_id: uuid.UUID, payload: ProjectOnDay) -> Project:
        project, status = await self._moving(project_id, payload, "close")
        project.closed_on = day_of(payload.on, project.completed_on)
        return await self._moved(project, status)

    async def cancel(self, project_id: uuid.UUID, payload: ProjectCancel) -> Project:
        project, status = await self._moving(project_id, payload, "cancel")
        project.cancelled_on = day_of(payload.on, project.started_on)
        project.status_reason = payload.reason
        return await self._moved(project, status)

    async def _moving(
        self, project_id: uuid.UUID, payload: ActionRequest, action: str
    ) -> tuple[Project, ProjectStatus]:
        """The project, and where the action takes it: `409` if it can't from where it stands."""
        project = await self.desk.to_change(project_id, permissions.UPDATE, payload.version)
        return project, ProjectStatus(MACHINE.target(action, project.status))

    async def _moved(self, project: Project, status: ProjectStatus) -> Project:
        project.status = status
        await follow_account(self.session, project)
        await self.session.commit()
        await self.session.refresh(project)
        return project
