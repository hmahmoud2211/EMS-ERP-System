"""Module loading, registries, and OpenAPI conventions (ARCHITECTURE §6.3, API_CONVENTIONS §16)."""

import re
import sys
import types

import pytest
from fastapi import APIRouter

from app.core.config import Settings
from app.core.modules import import_models, register_modules
from app.main import build_registry, create_app
from app.shared.registries import ModuleRegistry, RegistryError

OPERATION_ID = re.compile(r"[a-z][a-z0-9]*_[a-z][a-z0-9-]*_[a-z][a-z0-9_]*")


def test_registers_each_installed_module_through_its_register_hook(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    router = APIRouter(prefix="/synthetic")
    definition = types.ModuleType("app.modules.synthetic.module")
    definition.register = lambda registry: registry.add_router(router)  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "app.modules.synthetic", types.ModuleType("synthetic"))
    monkeypatch.setitem(sys.modules, "app.modules.synthetic.module", definition)

    registry = ModuleRegistry()
    register_modules(registry, ["synthetic"])
    assert registry.routers == [router]


def test_import_models_skips_a_module_without_models(monkeypatch: pytest.MonkeyPatch) -> None:
    package = types.ModuleType("app.modules.synthetic")
    package.__path__ = []  # A package with no models.py.
    monkeypatch.setitem(sys.modules, "app.modules.synthetic", package)
    import_models(["synthetic"])
    assert "app.modules.synthetic.models" not in sys.modules


def test_an_unknown_installed_module_fails_loudly() -> None:
    with pytest.raises(ModuleNotFoundError):
        import_models(["no_such_module"])


def test_registries_reject_duplicates() -> None:
    registry = build_registry(module_ids=())
    router = APIRouter()
    registry.add_router(router)
    with pytest.raises(RegistryError):
        registry.add_router(router)
    with pytest.raises(RegistryError):
        registry.add_readiness_check("database", registry.readiness_checks["database"])


def test_operation_ids_are_unique_and_follow_the_convention(settings: Settings) -> None:
    schema = create_app(settings, configure_logging=False).openapi()
    operation_ids = [
        operation["operationId"] for path in schema["paths"].values() for operation in path.values()
    ]
    assert len(operation_ids) == len(set(operation_ids))
    assert [op for op in operation_ids if not OPERATION_ID.fullmatch(op)] == []
    assert {"health_get_live", "health_get_ready"} <= set(operation_ids)
