"""Registers the `notifications` module with the kernel (ARCHITECTURE §6.3, D-091).

It sets the sink that records what other modules' notification types describe, declares its
permission and flags, and schedules delivery every minute and retention daily. Its module flag
starts off until Phase 2 passes its gate; push stays off until a gateway is chosen (Q-018).
"""

from app.modules.notifications.permissions import MODULE_ID, PERMISSIONS
from app.modules.notifications.routers import ROUTERS
from app.modules.notifications.services.cleanup import CLEANUP_JOB
from app.modules.notifications.services.delivery import DELIVERY_JOB
from app.modules.notifications.services.policy import FLAGS
from app.modules.notifications.services.recorder import NotificationRecorder
from app.shared.registries import ModuleRegistry


def register(registry: ModuleRegistry) -> None:
    registry.add_permissions(MODULE_ID, *PERMISSIONS)
    registry.add_feature_flags(MODULE_ID, *FLAGS)
    for router in ROUTERS:
        registry.add_router(router)
    registry.set_notification_sink(NotificationRecorder(registry))
    registry.add_scheduled_job(MODULE_ID, DELIVERY_JOB)
    registry.add_scheduled_job(MODULE_ID, CLEANUP_JOB)
