"""Access declarations shared by the module's routers (API_CONVENTIONS §17)."""

from typing import Annotated, Any, Final

from fastapi import Depends

from app.core.exceptions import error_responses
from app.core.permissions import AccessContext, Member, require_membership, require_permission
from app.modules.attendance import permissions

TAGS: list[str | Any] = ["attendance"]
CONFLICT_RESPONSES: Final = error_responses(409)

CanView = Annotated[AccessContext, Depends(require_permission(permissions.VIEW))]
CanManageSchedules = Annotated[
    AccessContext, Depends(require_permission(permissions.SCHEDULES_MANAGE))
]
# The signed-in person's own days, with no permission (PERMISSIONS §6.2).
Own = Annotated[Member, Depends(require_membership(permissions.MODULE_ID))]
