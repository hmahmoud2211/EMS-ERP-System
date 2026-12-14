"""Access declarations and dependencies shared by the module's routers (API_CONVENTIONS §17)."""

from typing import Annotated, Any

from fastapi import Depends

from app.core.exceptions import error_responses
from app.core.permissions import AccessContext, require_permission
from app.core.resources import Resources
from app.modules.users import permissions
from app.modules.users.services.passwords import Passwords, passwords_for

TAGS: list[str | Any] = ["users"]
CONFLICT_RESPONSES = error_responses(409)

CanView = Annotated[AccessContext, Depends(require_permission(permissions.VIEW))]
CanCreate = Annotated[AccessContext, Depends(require_permission(permissions.CREATE))]
CanUpdate = Annotated[AccessContext, Depends(require_permission(permissions.UPDATE))]
CanSuspend = Annotated[AccessContext, Depends(require_permission(permissions.SUSPEND))]
CanUnlock = Annotated[AccessContext, Depends(require_permission(permissions.UNLOCK))]
CanRevokeSessions = Annotated[
    AccessContext, Depends(require_permission(permissions.REVOKE_SESSIONS))
]
CanResetMfa = Annotated[AccessContext, Depends(require_permission(permissions.RESET_MFA))]


def _passwords(resources: Resources) -> Passwords:
    return passwords_for(resources.settings)


PasswordHasher = Annotated[Passwords, Depends(_passwords)]
