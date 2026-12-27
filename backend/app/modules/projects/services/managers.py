"""Who manages a project, and telling them when somebody else says so (D-135, as D-122)."""

import uuid

from app.modules.projects.events import PROJECT_ASSIGNED, ProjectAssigned
from app.modules.projects.models import Project
from app.modules.projects.services.access import ProjectDesk
from app.modules.projects.services.checks import invalid
from app.modules.users.interface import may_take
from app.shared.services.outbox import emit


async def check_manager(desk: ProjectDesk, permission: str, user_id: uuid.UUID) -> None:
    """The caller, or anybody else whose projects they may change."""
    if not await may_take(desk.session, desk.registry, desk.caller, permission, user_id):
        raise invalid("manager_user_id")


async def tell_manager(desk: ProjectDesk, project: Project) -> None:
    """Nobody is told what they did themselves."""
    if project.manager_user_id == desk.user_id:
        return
    await emit(
        desk.session,
        PROJECT_ASSIGNED,
        ProjectAssigned(project_id=project.id, user_id=project.manager_user_id),
        aggregate_id=project.id,
        organization_id=desk.organization_id,
    )
