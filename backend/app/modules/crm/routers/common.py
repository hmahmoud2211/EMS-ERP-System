"""Access declarations shared by the module's routers (API_CONVENTIONS §17)."""

from collections.abc import Awaitable, Callable
from typing import Annotated, Any, Final

from fastapi import Depends, Request

from app.core.database import DbSession
from app.core.exceptions import error_responses
from app.core.permissions import AccessContext, require_permission
from app.modules.crm import permissions
from app.modules.crm.services.access import CrmDesk
from app.shared.registries import get_registry

TAGS: list[str | Any] = ["crm"]
CONFLICT_RESPONSES: Final = error_responses(409)

# The organization's lists: everybody's who sees the CRM, and changed by whoever sets it up.
CanView = Annotated[AccessContext, Depends(require_permission(permissions.VIEW))]
CanManagePipeline = Annotated[
    AccessContext, Depends(require_permission(permissions.PIPELINE_MANAGE))
]


def _desk(permission: str) -> Callable[..., Awaitable[CrmDesk]]:
    """The caller's records, for a route that needs the permission."""
    rule = require_permission(permission)

    async def open_desk(
        session: DbSession, access: Annotated[AccessContext, Depends(rule)], request: Request
    ) -> CrmDesk:
        return CrmDesk(session, get_registry(request.app), access)

    return open_desk


ViewDesk = Annotated[CrmDesk, Depends(_desk(permissions.VIEW))]
CreateDesk = Annotated[CrmDesk, Depends(_desk(permissions.CREATE))]
UpdateDesk = Annotated[CrmDesk, Depends(_desk(permissions.UPDATE))]
DeleteDesk = Annotated[CrmDesk, Depends(_desk(permissions.DELETE))]
ActivityDesk = Annotated[CrmDesk, Depends(_desk(permissions.ACTIVITIES_MANAGE))]
