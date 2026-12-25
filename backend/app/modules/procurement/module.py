"""Registers the `procurement` module with the kernel (ARCHITECTURE §6.3, D-166 to D-171)."""

from app.modules.procurement.permissions import MODULE_FLAG, MODULE_ID, PERMISSIONS
from app.modules.procurement.routers import ROUTERS
from app.modules.procurement.services.documents import link_targets
from app.modules.procurement.services.imports.service import IMPORT
from app.modules.procurement.services.numbers import DOCUMENT_TYPES
from app.modules.procurement.services.order_approval import APPROVABLE_ORDER
from app.modules.procurement.services.request_approval import APPROVABLE_REQUEST
from app.modules.procurement.services.search import SOURCES
from app.shared.registries import ModuleRegistry


def register(registry: ModuleRegistry) -> None:
    registry.add_permissions(MODULE_ID, *PERMISSIONS)
    registry.add_feature_flags(MODULE_ID, MODULE_FLAG)
    for document_type in DOCUMENT_TYPES:
        registry.numbering.add(MODULE_ID, document_type)
    registry.approvals.add_types(MODULE_ID, APPROVABLE_REQUEST, APPROVABLE_ORDER)
    registry.search.add_sources(MODULE_ID, *SOURCES)
    registry.document_links.add_targets(MODULE_ID, *link_targets(registry))
    registry.files.add_purposes(MODULE_ID, IMPORT)
    for router in ROUTERS:
        registry.add_router(router)
