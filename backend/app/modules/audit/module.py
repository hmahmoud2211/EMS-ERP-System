"""Registers the `audit` module with the kernel (ARCHITECTURE §6.3)."""

from app.modules.audit.permissions import MODULE_ID, PERMISSIONS
from app.modules.audit.routers import ROUTERS
from app.modules.audit.services.verification import VERIFICATION_JOB
from app.shared.registries import ModuleRegistry


def register(registry: ModuleRegistry) -> None:
    registry.add_permissions(MODULE_ID, *PERMISSIONS)
    for router in ROUTERS:
        registry.add_router(router)
    registry.add_scheduled_job(MODULE_ID, VERIFICATION_JOB)
