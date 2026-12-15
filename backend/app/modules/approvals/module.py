"""Registers the `approvals` module with the kernel (ARCHITECTURE §6.3).

It declares its permissions and events, its built-in approver resolvers, the escalation job, and
its own approvable record, the generic request, with its number sequence (D-090) and who may read
its files (D-092), and the notifications its events raise (D-091). Its module flag starts off until
Phase 2 passes its gate (MODULE_REGISTRY §5).
"""

from app.modules.approvals.events import EVENT_TYPES
from app.modules.approvals.models import GENERIC_REQUEST
from app.modules.approvals.permissions import MODULE_ID, PERMISSIONS
from app.modules.approvals.routers import ROUTERS
from app.modules.approvals.services.escalation import ESCALATION_JOB
from app.modules.approvals.services.generic_hook import GENERIC_REQUEST_TYPE, REQUEST_NUMBERS
from app.modules.approvals.services.notices import notification_types
from app.modules.approvals.services.request_files import ATTACHMENT, RequestReader
from app.modules.approvals.services.resolvers import BUILT_IN_RESOLVERS
from app.modules.approvals.services.search import GENERIC_REQUESTS
from app.shared.registries import ModuleRegistry
from app.shared.services.configuration import FeatureFlagDefinition

MODULE_FLAG = FeatureFlagDefinition("module.approvals", default=False)


def register(registry: ModuleRegistry) -> None:
    registry.add_permissions(MODULE_ID, *PERMISSIONS)
    registry.add_feature_flags(MODULE_ID, MODULE_FLAG)
    for router in ROUTERS:
        registry.add_router(router)
    registry.events.add_types(MODULE_ID, *EVENT_TYPES)
    registry.approvals.add_resolvers(MODULE_ID, *BUILT_IN_RESOLVERS)
    registry.add_scheduled_job(MODULE_ID, ESCALATION_JOB)
    registry.approvals.add_types(MODULE_ID, GENERIC_REQUEST_TYPE)
    registry.numbering.add(MODULE_ID, REQUEST_NUMBERS)
    registry.files.add_purposes(MODULE_ID, ATTACHMENT)
    registry.files.add_owner(MODULE_ID, GENERIC_REQUEST, RequestReader(registry))
    registry.add_notification_types(MODULE_ID, *notification_types(registry.approvals))
    registry.search.add_sources(MODULE_ID, GENERIC_REQUESTS)
