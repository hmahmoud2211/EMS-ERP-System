"""Access declarations shared by the module's routers (API_CONVENTIONS §17)."""

from typing import Annotated, Any

from fastapi import Depends

from app.core.permissions import AccessContext, require_permission
from app.modules.audit import permissions

TAGS: list[str | Any] = ["audit"]

CanViewTrail = Annotated[AccessContext, Depends(require_permission(permissions.VIEW))]
CanViewSecurityEvents = Annotated[
    AccessContext, Depends(require_permission(permissions.SECURITY_EVENTS_VIEW))
]
CanViewLoginHistory = Annotated[
    AccessContext, Depends(require_permission(permissions.LOGIN_HISTORY_VIEW))
]
