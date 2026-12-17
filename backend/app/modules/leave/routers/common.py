"""Access declarations shared by the module's routers (API_CONVENTIONS §17)."""

from datetime import UTC, datetime
from typing import Annotated, Any, Final

from fastapi import Depends

from app.core.exceptions import error_responses
from app.core.permissions import AccessContext, Member, require_membership, require_permission
from app.modules.leave import permissions

TAGS: list[str | Any] = ["leave"]
CONFLICT_RESPONSES: Final = error_responses(409)

CanView = Annotated[AccessContext, Depends(require_permission(permissions.VIEW))]
CanManageTypes = Annotated[AccessContext, Depends(require_permission(permissions.TYPES_MANAGE))]
CanManagePolicies = Annotated[
    AccessContext, Depends(require_permission(permissions.POLICIES_MANAGE))
]
CanManageRequests = Annotated[
    AccessContext, Depends(require_permission(permissions.REQUESTS_MANAGE))
]
CanAdjustBalances = Annotated[
    AccessContext, Depends(require_permission(permissions.BALANCES_ADJUST))
]
CanViewCalendar = Annotated[AccessContext, Depends(require_permission(permissions.CALENDAR_VIEW))]
# The signed-in person's own leave, with no permission (PERMISSIONS §6.2). Approvers read a
# request without one too: its own rules decide (`services/requests`).
Own = Annotated[Member, Depends(require_membership(permissions.MODULE_ID))]


async def current_time() -> datetime:
    """Which leave year it is, what has been given by now, and how late a request is go by."""
    return datetime.now(UTC)


Now = Annotated[datetime, Depends(current_time)]
