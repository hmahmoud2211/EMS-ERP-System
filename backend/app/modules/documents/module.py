"""Registers the `documents` module with the kernel (ARCHITECTURE §6.3, §14, D-092).

It declares its permissions, flags, and events; documents as an approvable record, with their
number sequence, who may read their files, and how search finds them; its notification types; and
its jobs, with those of the kernel's files, which it is the module to schedule. Its module flag
starts off until Phase 2 passes its gate, and the malware scan until an organization with a scanner
turns it on.
"""

from datetime import timedelta

from app.modules.documents.events import EVENT_TYPES
from app.modules.documents.models import DOCUMENT_TYPE
from app.modules.documents.permissions import MODULE_FLAG, MODULE_ID, PERMISSIONS, SCAN_FLAG
from app.modules.documents.routers import ROUTERS
from app.modules.documents.services.approval import APPROVABLE_DOCUMENT
from app.modules.documents.services.documents import DOCUMENT_NUMBERS
from app.modules.documents.services.expiry import EXPIRY_JOB
from app.modules.documents.services.files import VERSION_FILE, DocumentReader
from app.modules.documents.services.notices import notification_types
from app.modules.documents.services.retention import RETENTION_JOB
from app.modules.documents.services.search import DOCUMENTS
from app.shared.registries import ModuleRegistry
from app.shared.services.files.jobs import delete_unneeded, scan_pending
from app.shared.services.jobs import ScheduledJob

JOBS = (
    ScheduledJob("documents.scan_files", timedelta(minutes=1), scan_pending),
    ScheduledJob("documents.delete_files", timedelta(hours=24), delete_unneeded),
    RETENTION_JOB,
    EXPIRY_JOB,
)


def register(registry: ModuleRegistry) -> None:
    registry.add_permissions(MODULE_ID, *PERMISSIONS)
    registry.add_feature_flags(MODULE_ID, MODULE_FLAG, SCAN_FLAG)
    for router in ROUTERS:
        registry.add_router(router)
    registry.events.add_types(MODULE_ID, *EVENT_TYPES)
    registry.numbering.add(MODULE_ID, DOCUMENT_NUMBERS)
    registry.approvals.add_types(MODULE_ID, APPROVABLE_DOCUMENT)
    registry.files.add_purposes(MODULE_ID, VERSION_FILE)
    registry.files.add_owner(MODULE_ID, DOCUMENT_TYPE, DocumentReader(registry))
    registry.add_notification_types(MODULE_ID, *notification_types(registry))
    registry.search.add_sources(MODULE_ID, DOCUMENTS)
    for job in JOBS:
        registry.add_scheduled_job(MODULE_ID, job)
