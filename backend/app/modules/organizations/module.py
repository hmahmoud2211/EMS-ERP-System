"""Registers the `organizations` module with the kernel (ARCHITECTURE §6.3)."""

from app.modules.organizations.permissions import MODULE_ID, PERMISSIONS
from app.modules.organizations.routers import ROUTERS
from app.shared.registries import ModuleRegistry


def register(registry: ModuleRegistry) -> None:
    registry.add_permissions(MODULE_ID, *PERMISSIONS)
    for router in ROUTERS:
        registry.add_router(router)
