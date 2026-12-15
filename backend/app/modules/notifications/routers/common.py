"""Access declarations shared by the module's routers (API_CONVENTIONS §17, D-091)."""

from typing import Annotated, Any

from fastapi import Depends

from app.core.permissions import AccessContext, Member, require_membership, require_permission
from app.modules.notifications import permissions

TAGS: list[str | Any] = ["notifications"]

# A member's own notifications, preferences, and devices.
Own = Annotated[Member, Depends(require_membership(permissions.MODULE_ID))]
CanManageTypes = Annotated[AccessContext, Depends(require_permission(permissions.TYPES_MANAGE))]
