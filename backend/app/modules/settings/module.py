"""Registers the `settings` module with the kernel (ARCHITECTURE §6.3).

It provides the reader of the flags and module switches, and the organizations' security policies.
It declares the logo as an upload, which any member of the organization may read (D-127).
"""

from app.modules.settings.models import OrganizationBranding
from app.modules.settings.permissions import MODULE_ID, PERMISSIONS
from app.modules.settings.routers import ROUTERS
from app.modules.settings.services.branding import LOGO, may_read_logo
from app.modules.settings.services.configuration import CachedConfiguration
from app.modules.settings.services.policies import StoredPolicies
from app.shared.registries import ModuleRegistry


def register(registry: ModuleRegistry) -> None:
    registry.add_permissions(MODULE_ID, *PERMISSIONS)
    for router in ROUTERS:
        registry.add_router(router)
    registry.set_configuration_reader(CachedConfiguration(registry))
    registry.set_security_policies(StoredPolicies(registry))
    registry.files.add_purposes(MODULE_ID, LOGO)
    registry.files.add_owner(MODULE_ID, OrganizationBranding.__audit__.entity_type, may_read_logo)
