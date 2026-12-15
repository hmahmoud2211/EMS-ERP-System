"""Registers the `finance` module with the kernel (ARCHITECTURE §6.3, D-095).

It declares its permissions, flag, numbered document type, posting kinds, and events. Its module
flag starts off until Phase 2 passes its gate.
"""

from app.modules.finance.events import EVENT_TYPES
from app.modules.finance.numbering import JOURNAL_ENTRY
from app.modules.finance.permissions import MODULE_FLAG, MODULE_ID, PERMISSIONS
from app.modules.finance.postings import KINDS
from app.modules.finance.routers import ROUTERS
from app.shared.registries import ModuleRegistry


def register(registry: ModuleRegistry) -> None:
    registry.add_permissions(MODULE_ID, *PERMISSIONS)
    registry.add_feature_flags(MODULE_ID, MODULE_FLAG)
    for router in ROUTERS:
        registry.add_router(router)
    registry.numbering.add(MODULE_ID, JOURNAL_ENTRY)
    registry.postings.add(MODULE_ID, *KINDS)
    registry.events.add_types(MODULE_ID, *EVENT_TYPES)
