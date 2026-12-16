"""Registers the `search` module with the kernel (ARCHITECTURE §6.3, D-094)."""

from typing import Final

from app.modules.search.router import MODULE_ID, router
from app.shared.registries import ModuleRegistry
from app.shared.services.configuration import FeatureFlagDefinition

MODULE_FLAG: Final = FeatureFlagDefinition("module.search", default=True)


def register(registry: ModuleRegistry) -> None:
    registry.add_feature_flags(MODULE_ID, MODULE_FLAG)
    registry.add_router(router)
