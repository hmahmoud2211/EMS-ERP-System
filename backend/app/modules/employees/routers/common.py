"""Access declarations shared by the module's routers (API_CONVENTIONS §17)."""

from typing import Annotated, Any

from fastapi import Depends

from app.core.exceptions import error_responses
from app.core.permissions import AccessContext, require_permission
from app.modules.employees import permissions

TAGS: list[str | Any] = ["employees"]
CONFLICT_RESPONSES = error_responses(409)

CanViewDirectory = Annotated[AccessContext, Depends(require_permission(permissions.DIRECTORY_VIEW))]
CanView = Annotated[AccessContext, Depends(require_permission(permissions.VIEW))]
CanCreate = Annotated[AccessContext, Depends(require_permission(permissions.CREATE))]
CanUpdate = Annotated[AccessContext, Depends(require_permission(permissions.UPDATE))]
CanDelete = Annotated[AccessContext, Depends(require_permission(permissions.DELETE))]
