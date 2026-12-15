"""Registers the `calendar` module with the kernel (ARCHITECTURE §6.3, §14, D-093).

It declares its permissions, flag, events, notification types, the reminder job, and its source for
global search. Its module
flag starts off until Phase 2 passes its gate.
"""

from app.modules.calendar.events import EVENT_TYPES
from app.modules.calendar.permissions import MODULE_FLAG, MODULE_ID, PERMISSIONS
from app.modules.calendar.routers import ROUTERS
from app.modules.calendar.services.notices import NOTIFICATION_TYPES
from app.modules.calendar.services.reminders import REMINDER_JOB
from app.modules.calendar.services.search import EVENTS
from app.shared.registries import ModuleRegistry


def register(registry: ModuleRegistry) -> None:
    registry.add_permissions(MODULE_ID, *PERMISSIONS)
    registry.add_feature_flags(MODULE_ID, MODULE_FLAG)
    for router in ROUTERS:
        registry.add_router(router)
    registry.events.add_types(MODULE_ID, *EVENT_TYPES)
    registry.add_notification_types(MODULE_ID, *NOTIFICATION_TYPES)
    registry.add_scheduled_job(MODULE_ID, REMINDER_JOB)
    registry.search.add_sources(MODULE_ID, EVENTS)
