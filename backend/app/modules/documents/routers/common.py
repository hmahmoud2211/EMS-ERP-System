"""Access declarations shared by the module's routers (API_CONVENTIONS §17)."""

from typing import Annotated, Any

from fastapi import Depends

from app.core.exceptions import error_responses
from app.core.permissions import AccessContext, Member, require_membership, require_permission
from app.modules.documents import permissions

TAGS: list[str | Any] = ["documents"]
CONFLICT_RESPONSES = error_responses(409, 422)

# Files are the caller's own uploads, or belong to records whose modules say who may read them.
Own = Annotated[Member, Depends(require_membership(permissions.MODULE_ID))]
# Approvers read a document without `documents.view`, so its own rules decide (`services/access`).
Reader = Own
CanView = Annotated[AccessContext, Depends(require_permission(permissions.VIEW))]
CanCreate = Annotated[AccessContext, Depends(require_permission(permissions.CREATE))]
CanUpdate = Annotated[AccessContext, Depends(require_permission(permissions.UPDATE))]
CanDelete = Annotated[AccessContext, Depends(require_permission(permissions.DELETE))]
CanManageFolders = Annotated[AccessContext, Depends(require_permission(permissions.FOLDERS_MANAGE))]
CanManageRetention = Annotated[
    AccessContext, Depends(require_permission(permissions.RETENTION_MANAGE))
]
