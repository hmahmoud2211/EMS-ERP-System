"""Registers the `procurement` module with the kernel (ARCHITECTURE §6.3, D-166)."""

from app.modules.procurement.permissions import MODULE_FLAG, MODULE_ID, PERMISSIONS
from app.modules.procurement.routers import ROUTERS
from app.modules.procurement.services.documents import LINK_TARGET
from app.modules.procurement.services.numbers import SUPPLIER_NUMBERS
from app.modules.procurement.services.search import SOURCE
from app.shared.registries import ModuleRegistry


def register(registry: ModuleRegistry) -> None:
    registry.add_permissions(MODULE_ID, *PERMISSIONS)
    registry.add_feature_flags(MODULE_ID, MODULE_FLAG)
    registry.numbering.add(MODULE_ID, SUPPLIER_NUMBERS)
    registry.search.add_sources(MODULE_ID, SOURCE)
    registry.document_links.add_targets(MODULE_ID, LINK_TARGET)
    for router in ROUTERS:
        registry.add_router(router)
