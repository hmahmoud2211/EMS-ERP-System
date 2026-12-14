"""Access declarations shared by the module's routers (API_CONVENTIONS §17)."""

from typing import Annotated, Any

from fastapi import Depends

from app.core.exceptions import error_responses
from app.core.permissions import AccessContext, require_permission
from app.modules.access import permissions

TAGS: list[str | Any] = ["access"]
CONFLICT_RESPONSES = error_responses(409)

CanViewPermissions = Annotated[
    AccessContext, Depends(require_permission(permissions.PERMISSIONS_VIEW))
]
CanViewRoles = Annotated[AccessContext, Depends(require_permission(permissions.ROLES_VIEW))]
CanCreateRoles = Annotated[AccessContext, Depends(require_permission(permissions.ROLES_CREATE))]
CanUpdateRoles = Annotated[AccessContext, Depends(require_permission(permissions.ROLES_UPDATE))]
CanDeleteRoles = Annotated[AccessContext, Depends(require_permission(permissions.ROLES_DELETE))]
CanViewAssignments = Annotated[
    AccessContext, Depends(require_permission(permissions.ASSIGNMENTS_VIEW))
]
CanManageAssignments = Annotated[
    AccessContext, Depends(require_permission(permissions.ASSIGNMENTS_MANAGE))
]
