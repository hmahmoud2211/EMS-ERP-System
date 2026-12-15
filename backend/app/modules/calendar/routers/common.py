"""Access declarations shared by the module's routers (API_CONVENTIONS §17).

Changing, cancelling, and answering an event need no permission of their own here: its organizer,
a manager, or an attendee may, as `services/access` says.
"""

from typing import Annotated, Any

from fastapi import Depends

from app.core.exceptions import error_responses
from app.core.permissions import AccessContext, require_permission
from app.modules.calendar import permissions

TAGS: list[str | Any] = ["calendar"]
CONFLICT_RESPONSES = error_responses(409, 422)

CanView = Annotated[AccessContext, Depends(require_permission(permissions.VIEW))]
CanCreateEvents = Annotated[AccessContext, Depends(require_permission(permissions.EVENTS_CREATE))]
CanManageCalendars = Annotated[
    AccessContext, Depends(require_permission(permissions.WORK_CALENDARS_MANAGE))
]
CanManageHolidays = Annotated[
    AccessContext, Depends(require_permission(permissions.HOLIDAYS_MANAGE))
]
