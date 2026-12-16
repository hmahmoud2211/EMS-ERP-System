"""Registers the `attendance` module with the kernel (ARCHITECTURE §6.3, D-103, D-104)."""

from app.modules.attendance.events import EVENT_TYPES
from app.modules.attendance.permissions import LOCATION_FLAG, MODULE_FLAG, MODULE_ID, PERMISSIONS
from app.modules.attendance.repositories.usage import USAGE_CHECKS
from app.modules.attendance.routers import ROUTERS
from app.modules.attendance.services.approvals import APPROVABLES
from app.modules.attendance.services.closing import CLOSING_JOB
from app.modules.attendance.services.notices import NOTIFICATION_TYPES
from app.modules.attendance.services.numbers import CORRECTION_NUMBERS, OVERTIME_NUMBERS
from app.shared.registries import ModuleRegistry


def register(registry: ModuleRegistry) -> None:
    registry.add_permissions(MODULE_ID, *PERMISSIONS)
    registry.add_feature_flags(MODULE_ID, MODULE_FLAG, LOCATION_FLAG)
    registry.events.add_types(MODULE_ID, *EVENT_TYPES)
    registry.numbering.add(MODULE_ID, CORRECTION_NUMBERS, OVERTIME_NUMBERS)
    registry.approvals.add_types(MODULE_ID, *APPROVABLES)
    registry.add_notification_types(MODULE_ID, *NOTIFICATION_TYPES)
    registry.add_scheduled_job(MODULE_ID, CLOSING_JOB)
    for router in ROUTERS:
        registry.add_router(router)
    # A location stays active while somebody is to work there.
    for target, check in USAGE_CHECKS.items():
        registry.add_usage_check(target, check)
