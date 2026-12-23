"""Registers the `crm` module with the kernel (ARCHITECTURE §6.3, D-121, D-122, D-125, D-132)."""

from app.modules.crm.events import EVENT_TYPES
from app.modules.crm.permissions import MODULE_FLAG, MODULE_ID, PERMISSIONS
from app.modules.crm.routers import ROUTERS
from app.modules.crm.services.documents import link_targets
from app.modules.crm.services.imports.service import IMPORT
from app.modules.crm.services.notices import NOTIFICATION_TYPES
from app.modules.crm.services.numbers import DOCUMENT_TYPES
from app.modules.crm.services.reminders import REMINDER_JOB
from app.modules.crm.services.search import SOURCES
from app.modules.crm.services.setup import set_up_pipeline
from app.shared.registries import ModuleRegistry


def register(registry: ModuleRegistry) -> None:
    registry.add_permissions(MODULE_ID, *PERMISSIONS)
    registry.add_feature_flags(MODULE_ID, MODULE_FLAG)
    registry.files.add_purposes(MODULE_ID, IMPORT)
    for document_type in DOCUMENT_TYPES:
        registry.numbering.add(MODULE_ID, document_type)
    registry.events.add_types(MODULE_ID, *EVENT_TYPES)
    registry.add_notification_types(MODULE_ID, *NOTIFICATION_TYPES)
    registry.add_scheduled_job(MODULE_ID, REMINDER_JOB)
    registry.search.add_sources(MODULE_ID, *SOURCES)
    registry.add_organization_setup(set_up_pipeline)
    registry.document_links.add_targets(MODULE_ID, *link_targets(registry))
    for router in ROUTERS:
        registry.add_router(router)
