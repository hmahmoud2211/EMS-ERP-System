"""Registers the `employees` module with the kernel (ARCHITECTURE §6.3)."""

from app.modules.employees.permissions import MODULE_ID, PERMISSIONS
from app.modules.employees.repositories.usage import USAGE_CHECKS
from app.modules.employees.routers import ROUTERS
from app.shared.registries import ModuleRegistry


def register(registry: ModuleRegistry) -> None:
    registry.add_permissions(MODULE_ID, *PERMISSIONS)
    for router in ROUTERS:
        registry.add_router(router)
    # Structure records stay active while anyone still employed is placed in them.
    for target, check in USAGE_CHECKS.items():
        registry.add_usage_check(target, check)
