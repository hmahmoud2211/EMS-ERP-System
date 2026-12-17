"""Registers the `leave` module with the kernel (ARCHITECTURE §6.3, D-107)."""

from app.modules.leave.events import BALANCES_DUE, EVENT_TYPES
from app.modules.leave.permissions import MODULE_FLAG, MODULE_ID, PERMISSIONS
from app.modules.leave.routers import ROUTERS
from app.modules.leave.services.approvals import APPROVABLES
from app.modules.leave.services.documents import FILE_OWNERS, LEAVE_DOCUMENT
from app.modules.leave.services.following import FOLLOWING_JOB, on_balances_due
from app.modules.leave.services.notices import NOTIFICATION_TYPES
from app.modules.leave.services.numbers import LEAVE_NUMBERS
from app.shared.registries import ModuleRegistry


def register(registry: ModuleRegistry) -> None:
    registry.add_permissions(MODULE_ID, *PERMISSIONS)
    registry.add_feature_flags(MODULE_ID, MODULE_FLAG)
    registry.events.add_types(MODULE_ID, *EVENT_TYPES)
    registry.events.add_handler(BALANCES_DUE, on_balances_due)
    registry.numbering.add(MODULE_ID, LEAVE_NUMBERS)
    registry.approvals.add_types(MODULE_ID, *APPROVABLES)
    registry.add_notification_types(MODULE_ID, *NOTIFICATION_TYPES)
    registry.add_scheduled_job(MODULE_ID, FOLLOWING_JOB)
    registry.files.add_purposes(MODULE_ID, LEAVE_DOCUMENT)
    for entity_type, may_read in FILE_OWNERS.items():
        registry.files.add_owner(MODULE_ID, entity_type, may_read)
    for router in ROUTERS:
        registry.add_router(router)
