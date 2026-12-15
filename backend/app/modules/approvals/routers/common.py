"""Access declarations shared by the module's routers (API_CONVENTIONS §17)."""

from typing import Annotated, Any

from fastapi import Depends

from app.core.exceptions import error_responses
from app.core.permissions import AccessContext, Member, require_membership, require_permission
from app.modules.approvals import permissions

TAGS: list[str | Any] = ["approvals"]
CONFLICT_RESPONSES = error_responses(409, 422)

CanAct = Annotated[AccessContext, Depends(require_permission(permissions.TASKS_ACT))]
# The people in an approval read it without a permission; `services/instances` says who.
Involved = Annotated[Member, Depends(require_membership(permissions.MODULE_ID))]
CanViewRequests = Annotated[AccessContext, Depends(require_permission(permissions.REQUESTS_VIEW))]
CanViewWorkflows = Annotated[AccessContext, Depends(require_permission(permissions.WORKFLOWS_VIEW))]
CanManageWorkflows = Annotated[
    AccessContext, Depends(require_permission(permissions.WORKFLOWS_MANAGE))
]
CanCreateRequests = Annotated[
    AccessContext, Depends(require_permission(permissions.REQUESTS_CREATE))
]
CanManageRequestTypes = Annotated[
    AccessContext, Depends(require_permission(permissions.REQUEST_TYPES_MANAGE))
]
CanManageForms = Annotated[AccessContext, Depends(require_permission(permissions.FORMS_MANAGE))]
