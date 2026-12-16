"""Registers the `employees` module with the kernel (ARCHITECTURE §6.3)."""

from app.modules.employees.events import EVENT_TYPES
from app.modules.employees.permissions import MODULE_ID, PERMISSIONS
from app.modules.employees.placement import EmployeePlacements, memberships
from app.modules.employees.repositories.usage import USAGE_CHECKS
from app.modules.employees.routers import ROUTERS
from app.modules.employees.services.search import EMPLOYEES
from app.shared.registries import ModuleRegistry
from app.shared.services.configuration import FeatureFlagDefinition


def register(registry: ModuleRegistry) -> None:
    registry.add_permissions(MODULE_ID, *PERMISSIONS)
    # Phase 1 ships the basic employee record, so the module starts on (MODULE_REGISTRY §5).
    registry.add_feature_flags(MODULE_ID, FeatureFlagDefinition("module.employees", default=True))
    registry.events.add_types(MODULE_ID, *EVENT_TYPES)
    for router in ROUTERS:
        registry.add_router(router)
    # Structure records stay active while anyone still employed is placed in them.
    for target, check in USAGE_CHECKS.items():
        registry.add_usage_check(target, check)
    # Where each signed-in user works, for the data scopes, and who belongs where (D-072).
    registry.set_placement_provider(EmployeePlacements())
    registry.add_membership_query(memberships)
    registry.search.add_sources(MODULE_ID, EMPLOYEES)
