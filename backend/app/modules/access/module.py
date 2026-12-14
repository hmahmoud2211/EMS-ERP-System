"""Registers the `access` module with the kernel (ARCHITECTURE §6.3).

It provides the permission resolver (`require_permission`) and the memberships that come from role
assignments. Permissions themselves are synced to the database by `sync_permissions`.
"""

from app.modules.access.permissions import MODULE_ID, PERMISSIONS
from app.modules.access.repositories.assignments import memberships
from app.modules.access.routers import ROUTERS
from app.modules.access.services.resolver import AccessResolver
from app.shared.registries import ModuleRegistry


def register(registry: ModuleRegistry) -> None:
    registry.add_permissions(MODULE_ID, *PERMISSIONS)
    for router in ROUTERS:
        registry.add_router(router)
    registry.set_permission_resolver(AccessResolver(registry))
    registry.add_membership_query(memberships)
