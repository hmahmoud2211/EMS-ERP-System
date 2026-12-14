"""Registers the `users` module with the kernel (ARCHITECTURE §6.3)."""

from app.modules.users.permissions import MODULE_ID, PERMISSIONS
from app.modules.users.routers import ROUTERS
from app.shared.registries import ModuleRegistry


def register(registry: ModuleRegistry) -> None:
    registry.add_permissions(MODULE_ID, *PERMISSIONS)
    for router in ROUTERS:
        registry.add_router(router)
