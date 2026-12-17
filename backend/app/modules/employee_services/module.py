"""Registers the `employee_services` module with the kernel (ARCHITECTURE §6.3, D-111).

It goes on with generic requests once `approvals` has approved them, so it handles that event, and
lets whoever does an order open the files of its request.
"""

from app.modules.approvals.interface import GENERIC_REQUEST, REQUEST_APPROVED
from app.modules.employee_services.events import EVENT_TYPES
from app.modules.employee_services.models import SERVICE_ORDER
from app.modules.employee_services.permissions import MODULE_FLAG, MODULE_ID, PERMISSIONS
from app.modules.employee_services.routers import ROUTERS
from app.modules.employee_services.services.files import RESULT, may_read_request, may_read_result
from app.modules.employee_services.services.notices import NOTIFICATION_TYPES
from app.modules.employee_services.services.opening import OrderOpener
from app.shared.registries import ModuleRegistry


def register(registry: ModuleRegistry) -> None:
    registry.add_permissions(MODULE_ID, *PERMISSIONS)
    registry.add_feature_flags(MODULE_ID, MODULE_FLAG)
    registry.events.add_types(MODULE_ID, *EVENT_TYPES)
    registry.events.add_handler(REQUEST_APPROVED, OrderOpener(registry))
    registry.files.add_purposes(MODULE_ID, RESULT)
    registry.files.add_owner(MODULE_ID, SERVICE_ORDER, may_read_result)
    registry.files.add_reader(GENERIC_REQUEST, may_read_request)
    registry.add_notification_types(MODULE_ID, *NOTIFICATION_TYPES)
    for router in ROUTERS:
        registry.add_router(router)
