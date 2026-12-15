"""Registers the `settings` module with the kernel (ARCHITECTURE §6.3).

It provides the reader of the flags and module switches, and the organizations' security policies.
"""

from app.modules.settings.permissions import MODULE_ID, PERMISSIONS
from app.modules.settings.routers import ROUTERS
from app.modules.settings.services.configuration import CachedConfiguration
from app.modules.settings.services.policies import StoredPolicies
from app.shared.registries import ModuleRegistry


def register(registry: ModuleRegistry) -> None:
    registry.add_permissions(MODULE_ID, *PERMISSIONS)
    for router in ROUTERS:
        registry.add_router(router)
    registry.set_configuration_reader(CachedConfiguration(registry))
    registry.set_security_policies(StoredPolicies(registry))
