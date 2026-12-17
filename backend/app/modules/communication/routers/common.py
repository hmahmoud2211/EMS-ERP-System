"""Access declarations shared by the module's routers (API_CONVENTIONS §17)."""

from datetime import UTC, datetime
from typing import Annotated, Any, Final

from fastapi import Depends

from app.core.exceptions import error_responses
from app.core.permissions import AccessContext, require_permission
from app.modules.communication import permissions

TAGS: list[str | Any] = ["communication"]
CONFLICT_RESPONSES: Final = error_responses(409)

CanView = Annotated[AccessContext, Depends(require_permission(permissions.VIEW))]
CanPublish = Annotated[AccessContext, Depends(require_permission(permissions.PUBLISH))]


async def current_time() -> datetime:
    """Which day it is, the last one an announcement is shown goes by."""
    return datetime.now(UTC)


Now = Annotated[datetime, Depends(current_time)]
