"""Access declarations shared by the module's routers (API_CONVENTIONS §17)."""

from collections.abc import Awaitable, Callable
from typing import Annotated, Any, Final

from fastapi import Depends, Request

from app.core.database import DbSession
from app.core.exceptions import error_responses
from app.core.permissions import AccessContext, Member, require_membership, require_permission
from app.modules.projects import permissions
from app.modules.projects.services.access import ProjectDesk
from app.shared.registries import get_registry

TAGS: list[str | Any] = ["projects"]
CONFLICT_RESPONSES: Final = error_responses(409)
# What the routes that answer with a project share: its value may be left out.
OPTIONS: Final[dict[str, Any]] = {
    "response_model_exclude_unset": True,
    "responses": CONFLICT_RESPONSES,
}
ITEM: Final = "/projects/{project_id}"
TASK: Final = "/project-tasks/{task_id}"

CanView = Annotated[AccessContext, Depends(require_permission(permissions.VIEW))]
CanManageCategories = Annotated[
    AccessContext, Depends(require_permission(permissions.CATEGORIES_MANAGE))
]


def _desk(permission: str) -> Callable[..., Awaitable[ProjectDesk]]:
    """The caller's projects, for a route that needs the permission."""
    rule = require_permission(permission)

    async def open_desk(
        session: DbSession, access: Annotated[AccessContext, Depends(rule)], request: Request
    ) -> ProjectDesk:
        return ProjectDesk(session, get_registry(request.app), access)

    return open_desk


async def _reader_desk(
    session: DbSession,
    member: Annotated[Member, Depends(require_membership(permissions.MODULE_ID))],
    request: Request,
) -> ProjectDesk:
    return ProjectDesk(session, get_registry(request.app), member)


# Approvers read a budget without a permission: its own rules decide (`services/budget_access`).
ReadDesk = Annotated[ProjectDesk, Depends(_reader_desk)]
ViewDesk = Annotated[ProjectDesk, Depends(_desk(permissions.VIEW))]
CreateDesk = Annotated[ProjectDesk, Depends(_desk(permissions.CREATE))]
UpdateDesk = Annotated[ProjectDesk, Depends(_desk(permissions.UPDATE))]
DeleteDesk = Annotated[ProjectDesk, Depends(_desk(permissions.DELETE))]
PlanDesk = Annotated[ProjectDesk, Depends(_desk(permissions.TASKS_MANAGE))]
BudgetsViewDesk = Annotated[ProjectDesk, Depends(_desk(permissions.BUDGETS_VIEW))]
BudgetsDesk = Annotated[ProjectDesk, Depends(_desk(permissions.BUDGETS_MANAGE))]
MembersDesk = Annotated[ProjectDesk, Depends(_desk(permissions.MEMBERS_MANAGE))]
