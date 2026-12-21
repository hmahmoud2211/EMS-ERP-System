"""Registers the `contracts` module with the kernel (ARCHITECTURE §6.3, D-130)."""

from app.modules.contracts.events import EVENT_TYPES
from app.modules.contracts.permissions import MODULE_FLAG, MODULE_ID, PERMISSIONS
from app.modules.contracts.routers import ROUTERS
from app.modules.contracts.services.approval import APPROVABLE_CONTRACT
from app.modules.contracts.services.documents import link_targets
from app.modules.contracts.services.notices import NOTIFICATION_TYPES
from app.modules.contracts.services.numbers import DOCUMENT_TYPES
from app.modules.contracts.services.reminders import REMINDER_JOB
from app.modules.contracts.services.search import SOURCES
from app.modules.contracts.services.variation_approval import APPROVABLE_VARIATION
from app.shared.registries import ModuleRegistry


def register(registry: ModuleRegistry) -> None:
    registry.add_permissions(MODULE_ID, *PERMISSIONS)
    registry.add_feature_flags(MODULE_ID, MODULE_FLAG)
    for document_type in DOCUMENT_TYPES:
        registry.numbering.add(MODULE_ID, document_type)
    registry.events.add_types(MODULE_ID, *EVENT_TYPES)
    registry.add_notification_types(MODULE_ID, *NOTIFICATION_TYPES)
    registry.approvals.add_types(MODULE_ID, APPROVABLE_CONTRACT, APPROVABLE_VARIATION)
    registry.add_scheduled_job(MODULE_ID, REMINDER_JOB)
    registry.search.add_sources(MODULE_ID, *SOURCES)
    registry.document_links.add_targets(MODULE_ID, *link_targets(registry))
    for router in ROUTERS:
        registry.add_router(router)
