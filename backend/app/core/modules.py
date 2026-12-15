"""Loads the installed modules through their register() hooks (ARCHITECTURE §4).

A module package `app.modules.<module_id>` provides `module.py` with `register(registry)`, and
optionally `models.py`, which Alembic imports so autogenerate sees every table.
"""

import importlib
import importlib.util
from collections.abc import Iterable
from typing import Protocol, cast

from app.shared.registries import ModuleRegistry


class ModuleDefinition(Protocol):
    def register(self, registry: ModuleRegistry) -> None: ...


def register_modules(registry: ModuleRegistry, module_ids: Iterable[str]) -> None:
    for module_id in module_ids:
        definition = importlib.import_module(f"app.modules.{module_id}.module")
        registry.modules.append(module_id)
        cast(ModuleDefinition, definition).register(registry)


KERNEL_MODELS = (
    "app.shared.models.reference",
    "app.shared.models.audit",
    "app.shared.models.outbox",
    "app.shared.models.idempotency",
    "app.shared.models.files",
)


def import_models(module_ids: Iterable[str]) -> None:
    """Imports the kernel's and each module's models so they are attached to Base.metadata."""
    for name in KERNEL_MODELS:
        importlib.import_module(name)
    for module_id in module_ids:
        name = f"app.modules.{module_id}.models"
        if importlib.util.find_spec(name) is not None:
            importlib.import_module(name)
