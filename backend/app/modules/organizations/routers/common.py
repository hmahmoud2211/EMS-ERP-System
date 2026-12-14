"""Access declarations and response helpers shared by the module's routers (API_CONVENTIONS §3)."""

from typing import Annotated, Any

from fastapi import Depends, Request, Response

from app.core.exceptions import error_responses
from app.core.permissions import AccessContext, require_permission
from app.modules.organizations import permissions

TAGS: list[str | Any] = ["organizations"]
CONFLICT_RESPONSES = error_responses(409)

CanView = Annotated[AccessContext, Depends(require_permission(permissions.VIEW))]
CanCreateOrganizations = Annotated[AccessContext, Depends(require_permission(permissions.CREATE))]
CanUpdateOrganizations = Annotated[AccessContext, Depends(require_permission(permissions.UPDATE))]
CanManageBranches = Annotated[
    AccessContext, Depends(require_permission(permissions.BRANCHES_MANAGE))
]
CanManageDepartments = Annotated[
    AccessContext, Depends(require_permission(permissions.DEPARTMENTS_MANAGE))
]
CanManageTeams = Annotated[AccessContext, Depends(require_permission(permissions.TEAMS_MANAGE))]
CanManagePositions = Annotated[
    AccessContext, Depends(require_permission(permissions.POSITIONS_MANAGE))
]


def set_location(request: Request, response: Response, route_name: str, **params: Any) -> None:
    """The `Location` header of a `201 Created` response."""
    path = request.app.url_path_for(route_name, **{k: str(v) for k, v in params.items()})
    response.headers["Location"] = str(path)
