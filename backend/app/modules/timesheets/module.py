"""Registers the `timesheets` module with the kernel (ARCHITECTURE §6.3, D-109)."""

from app.modules.timesheets.events import EVENT_TYPES
from app.modules.timesheets.permissions import MODULE_FLAG, MODULE_ID, PERMISSIONS
from app.modules.timesheets.routers import ROUTERS
from app.modules.timesheets.services.approvals import APPROVABLES
from app.modules.timesheets.services.notices import NOTIFICATION_TYPES
from app.modules.timesheets.services.numbers import TIMESHEET_NUMBERS
from app.shared.registries import ModuleRegistry


def register(registry: ModuleRegistry) -> None:
    registry.add_permissions(MODULE_ID, *PERMISSIONS)
    registry.add_feature_flags(MODULE_ID, MODULE_FLAG)
    registry.events.add_types(MODULE_ID, *EVENT_TYPES)
    registry.numbering.add(MODULE_ID, TIMESHEET_NUMBERS)
    registry.approvals.add_types(MODULE_ID, *APPROVABLES)
    registry.add_notification_types(MODULE_ID, *NOTIFICATION_TYPES)
    for router in ROUTERS:
        registry.add_router(router)
