"""Registers the `sales` module with the kernel (ARCHITECTURE §6.3, D-126)."""

from app.modules.sales.events import EVENT_TYPES
from app.modules.sales.models import REVISION
from app.modules.sales.permissions import MODULE_FLAG, MODULE_ID, PERMISSIONS
from app.modules.sales.routers import ROUTERS
from app.modules.sales.services.approval import APPROVABLE_QUOTATION
from app.modules.sales.services.expiry import EXPIRY_JOB
from app.modules.sales.services.notices import NOTIFICATION_TYPES
from app.modules.sales.services.numbers import DOCUMENT_TYPES
from app.modules.sales.services.pdfs import RevisionReader
from app.modules.sales.services.search import SOURCES
from app.shared.registries import ModuleRegistry


def register(registry: ModuleRegistry) -> None:
    registry.add_permissions(MODULE_ID, *PERMISSIONS)
    registry.add_feature_flags(MODULE_ID, MODULE_FLAG)
    for document_type in DOCUMENT_TYPES:
        registry.numbering.add(MODULE_ID, document_type)
    registry.events.add_types(MODULE_ID, *EVENT_TYPES)
    registry.add_notification_types(MODULE_ID, *NOTIFICATION_TYPES)
    registry.approvals.add_types(MODULE_ID, APPROVABLE_QUOTATION)
    registry.add_scheduled_job(MODULE_ID, EXPIRY_JOB)
    registry.search.add_sources(MODULE_ID, *SOURCES)
    # Its kept PDFs (D-127).
    registry.files.add_owner(MODULE_ID, REVISION, RevisionReader(registry))
    for router in ROUTERS:
        registry.add_router(router)
