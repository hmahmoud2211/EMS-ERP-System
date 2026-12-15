"""Permissions of the `calendar` module (PERMISSIONS §4.2, D-093).

Their descriptions are `permissions.calendar.*` in the module's catalogs. `calendar.view` opens the
calendar; each event's visibility says who sees it there. The scope of `calendar.events.create` is
the audience a caller may address: the organization, the departments it reaches, or, with any
narrower scope, only the people they invite. `calendar.events.manage` covers the same audiences of
other people's events, and never a meeting only its invitees see.
"""

from typing import Final

from app.core.permissions import PermissionDefinition
from app.shared.services.configuration import FeatureFlagDefinition

MODULE_ID: Final = "calendar"

VIEW: Final = "calendar.view"
EVENTS_CREATE: Final = "calendar.events.create"
EVENTS_MANAGE: Final = "calendar.events.manage"
WORK_CALENDARS_MANAGE: Final = "calendar.work_calendars.manage"
HOLIDAYS_MANAGE: Final = "calendar.holidays.manage"

PERMISSIONS: Final = (
    PermissionDefinition(VIEW, scoped=False),
    PermissionDefinition(EVENTS_CREATE),
    PermissionDefinition(EVENTS_MANAGE),
    PermissionDefinition(WORK_CALENDARS_MANAGE, scoped=False),
    PermissionDefinition(HOLIDAYS_MANAGE, scoped=False),
)

MODULE_FLAG: Final = FeatureFlagDefinition("module.calendar", default=False)
