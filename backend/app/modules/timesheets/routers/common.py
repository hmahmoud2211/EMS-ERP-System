"""Access declarations shared by the module's routers (API_CONVENTIONS §17)."""

from datetime import UTC, datetime
from typing import Annotated, Any, Final

from fastapi import Depends

from app.core.exceptions import error_responses
from app.core.permissions import AccessContext, Member, require_membership, require_permission
from app.modules.timesheets import permissions

TAGS: list[str | Any] = ["timesheets"]
CONFLICT_RESPONSES: Final = error_responses(409)

CanView = Annotated[AccessContext, Depends(require_permission(permissions.VIEW))]
CanManageActivities = Annotated[
    AccessContext, Depends(require_permission(permissions.ACTIVITIES_MANAGE))
]
CanReopen = Annotated[AccessContext, Depends(require_permission(permissions.REOPEN))]
# The signed-in person's own sheets, with no permission (PERMISSIONS §6.2). Approvers read a sheet
# without one too: its own rules decide (`services/timesheets`).
Own = Annotated[Member, Depends(require_membership(permissions.MODULE_ID))]


async def current_time() -> datetime:
    """Which week it is, and how late a sheet is, go by."""
    return datetime.now(UTC)


Now = Annotated[datetime, Depends(current_time)]
