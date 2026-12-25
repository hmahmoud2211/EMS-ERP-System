"""Registers the `inventory` module with the kernel (ARCHITECTURE §6.3, D-161 to D-163)."""

from app.modules.inventory.permissions import (
    MODULE_FLAG,
    MODULE_ID,
    NEGATIVE_STOCK_FLAG,
    PERMISSIONS,
)
from app.modules.inventory.repositories.usage import USAGE_CHECKS
from app.modules.inventory.routers import ROUTERS
from app.modules.inventory.services.documents import LINK_TARGET
from app.modules.inventory.services.imports.service import IMPORT
from app.modules.inventory.services.numbers import (
    ADJUSTMENT_NUMBERS,
    COUNT_NUMBERS,
    OPERATION_NUMBERS,
    PRODUCT_NUMBERS,
)
from app.modules.inventory.services.search import SOURCE
from app.modules.inventory.services.setup import set_up_catalogue
from app.shared.registries import ModuleRegistry


def register(registry: ModuleRegistry) -> None:
    registry.add_permissions(MODULE_ID, *PERMISSIONS)
    registry.add_feature_flags(MODULE_ID, MODULE_FLAG, NEGATIVE_STOCK_FLAG)
    registry.numbering.add(
        MODULE_ID, PRODUCT_NUMBERS, OPERATION_NUMBERS, ADJUSTMENT_NUMBERS, COUNT_NUMBERS
    )
    registry.search.add_sources(MODULE_ID, SOURCE)
    registry.add_organization_setup(set_up_catalogue)
    registry.document_links.add_targets(MODULE_ID, LINK_TARGET)
    registry.files.add_purposes(MODULE_ID, IMPORT)
    for router in ROUTERS:
        registry.add_router(router)
    # A branch stays active while one of its warehouses is.
    for target, check in USAGE_CHECKS.items():
        registry.add_usage_check(target, check)
