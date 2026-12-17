"""Access declarations shared by the module's routers (API_CONVENTIONS §17)."""

from datetime import UTC, datetime
from typing import Annotated, Any, Final

from fastapi import Depends

from app.core.exceptions import error_responses
from app.core.permissions import AccessContext, Member, require_membership, require_permission
from app.modules.employee_services import permissions

TAGS: list[str | Any] = ["employee services"]
CONFLICT_RESPONSES: Final = error_responses(409)

CanView = Annotated[AccessContext, Depends(require_permission(permissions.VIEW))]
CanFulfil = Annotated[AccessContext, Depends(require_permission(permissions.FULFIL))]
CanManageCatalogue = Annotated[
    AccessContext, Depends(require_permission(permissions.CATALOGUE_MANAGE))
]
# What somebody can ask for, and what became of it, with no permission (PERMISSIONS §6.2).
Own = Annotated[Member, Depends(require_membership(permissions.MODULE_ID))]


async def current_time() -> datetime:
    return datetime.now(UTC)


Now = Annotated[datetime, Depends(current_time)]
