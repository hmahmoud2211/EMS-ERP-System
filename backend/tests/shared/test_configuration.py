"""Feature flag declarations and the configuration they produce (MODULE_REGISTRY §1, §5; D-074)."""

import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.resources import AppResources
from app.main import build_registry
from app.shared.registries import ModuleRegistry, RegistryError
from app.shared.services.configuration import (
    Configuration,
    ConfigurationSource,
    FeatureFlagDefinition,
    default_configuration,
)


@pytest.mark.parametrize(
    "key", ["auth", "auth.", ".flag", "Auth.flag", "auth.Flag", "auth.flag.more", "auth-x.flag"]
)
def test_a_flag_key_names_a_module_and_a_flag(key: str) -> None:
    with pytest.raises(ValueError, match="must look like"):
        FeatureFlagDefinition(key, default=True)


def test_a_module_flag_names_the_module_it_gates() -> None:
    assert FeatureFlagDefinition("module.employees", default=True).gated_module == "employees"
    assert FeatureFlagDefinition("auth.biometric_unlock", default=True).gated_module is None


def test_a_module_declares_only_its_own_flags() -> None:
    registry = ModuleRegistry()
    registry.add_feature_flags(
        "crm",
        FeatureFlagDefinition("module.crm", default=False),
        FeatureFlagDefinition("crm.pipelines", default=True),
    )
    assert set(registry.feature_flags) == {"module.crm", "crm.pipelines"}
    for foreign in ("module.sales", "sales.pipelines", "crmx.pipelines"):
        with pytest.raises(RegistryError, match="outside module"):
            registry.add_feature_flags("crm", FeatureFlagDefinition(foreign, default=True))
    with pytest.raises(RegistryError, match="already registered"):
        registry.add_feature_flags("crm", FeatureFlagDefinition("crm.pipelines", default=False))


def test_the_installed_modules_declare_their_flags() -> None:
    registry = build_registry()
    defaults = {key: definition.default for key, definition in registry.feature_flags.items()}
    assert defaults == {
        "auth.biometric_unlock": True,
        "auth.employee_id_login": True,
        "module.employees": True,
        # On since Phase 2 passed its gate (MODULE_REGISTRY §5).
        "module.approvals": True,
        "module.calendar": True,
        "module.search": True,
        "module.documents": True,
        "module.finance": True,
        "module.notifications": True,
        # On since Phase 3 passed its gate.
        "module.attendance": True,
        "module.leave": True,
        "module.timesheets": True,
        "module.employee_services": True,
        "module.communication": True,
        # On since Phase 4 passed its gate.
        "module.crm": True,
        "module.sales": True,
        "module.tenders": True,
        "module.contracts": True,
        # Off until Phase 5 passes its gate.
        "module.projects": False,
        # Off until Phase 6 passes its gate.
        "module.inventory": False,
        "inventory.negative_stock_exceptions": False,
        "module.procurement": False,
        # Nobody's location is asked for unless the organization turns it on (D-104).
        "attendance.location_check": False,
        "notifications.email": True,
        # Off until the owner chooses a push gateway (Q-018).
        "notifications.push": False,
        # On only where the organization runs a scanner (D-092).
        "documents.malware_scan": False,
    }


def test_settings_registers_the_reader_and_the_policies_once() -> None:
    registry = build_registry()
    assert registry.configuration_reader is not None
    assert registry.security_policies is not None
    with pytest.raises(RegistryError):
        registry.set_configuration_reader(registry.configuration_reader)
    with pytest.raises(RegistryError):
        registry.set_security_policies(registry.security_policies)


def test_an_unknown_flag_is_off() -> None:
    configuration = Configuration({"auth.biometric_unlock": True})
    assert configuration.flag("auth.biometric_unlock")
    assert not configuration.flag("auth.unknown")


def test_a_module_is_on_unless_its_flag_is_off_or_it_was_switched_off() -> None:
    flags = {"module.crm": False, "module.sales": True}
    configuration = Configuration(flags, disabled_modules=frozenset({"sales"}))
    assert not configuration.module_enabled("crm")
    assert not configuration.module_enabled("sales")
    assert configuration.module_enabled("users")  # No flag: a platform module.


async def test_without_a_reader_the_defaults_apply(db_session: AsyncSession) -> None:
    definitions = {
        "module.crm": FeatureFlagDefinition("module.crm", default=False),
        "crm.pipelines": FeatureFlagDefinition("crm.pipelines", default=True),
    }
    source = ConfigurationSource(definitions)
    current = await source.for_organization(db_session, uuid.uuid7())
    assert current == default_configuration(definitions)
    assert not current.module_enabled("crm")
    assert source.gates("crm")
    assert not source.gates("users")


async def test_a_reader_is_asked_for_the_organization(db_session: AsyncSession) -> None:
    asked: list[uuid.UUID | None] = []

    async def reader(
        _: AsyncSession, resources: AppResources | None, organization_id: uuid.UUID | None
    ) -> Configuration:
        assert resources is None
        asked.append(organization_id)
        return Configuration({}, frozenset({"crm"}))

    organization_id = uuid.uuid7()
    source = ConfigurationSource({}, reader)
    current = await source.for_organization(db_session, organization_id)
    assert asked == [organization_id]
    assert not current.module_enabled("crm")
