"""Registers the `communication` module with the kernel (ARCHITECTURE §6.3, D-111)."""

from app.modules.communication.events import EVENT_TYPES
from app.modules.communication.models import ANNOUNCEMENT_TYPE
from app.modules.communication.permissions import MODULE_FLAG, MODULE_ID, PERMISSIONS
from app.modules.communication.routers import ROUTERS
from app.modules.communication.services.files import ATTACHMENT, AnnouncementReader
from app.modules.communication.services.notices import NOTIFICATION_TYPES
from app.shared.registries import ModuleRegistry


def register(registry: ModuleRegistry) -> None:
    registry.add_permissions(MODULE_ID, *PERMISSIONS)
    registry.add_feature_flags(MODULE_ID, MODULE_FLAG)
    registry.events.add_types(MODULE_ID, *EVENT_TYPES)
    registry.files.add_purposes(MODULE_ID, ATTACHMENT)
    registry.files.add_owner(MODULE_ID, ANNOUNCEMENT_TYPE, AnnouncementReader(registry))
    registry.add_notification_types(MODULE_ID, *NOTIFICATION_TYPES)
    for router in ROUTERS:
        registry.add_router(router)
