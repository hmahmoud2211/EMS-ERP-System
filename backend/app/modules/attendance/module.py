"""Registers the `attendance` module with the kernel (ARCHITECTURE §6.3, D-103)."""

from app.modules.attendance.permissions import MODULE_FLAG, MODULE_ID, PERMISSIONS
from app.modules.attendance.repositories.usage import USAGE_CHECKS
from app.modules.attendance.routers import ROUTERS
from app.shared.registries import ModuleRegistry


def register(registry: ModuleRegistry) -> None:
    registry.add_permissions(MODULE_ID, *PERMISSIONS)
    registry.add_feature_flags(MODULE_ID, MODULE_FLAG)
    for router in ROUTERS:
        registry.add_router(router)
    # A location stays active while somebody is to work there.
    for target, check in USAGE_CHECKS.items():
        registry.add_usage_check(target, check)
