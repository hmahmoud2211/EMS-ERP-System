"""Feature flags and module switches (MODULE_REGISTRY §1, §5; D-074).

Each module declares its flags in `register()` (`ModuleRegistry.add_feature_flags`), with a default.
A `module.<id>` flag gates a whole module: while it is off, or while the organization has switched
the module off, its permission checks answer `403 module_disabled`. Modules without one, such as
the platform modules, are always on.

`settings` registers the reader that applies the deployment's and each organization's choices.
Without it, every flag has its default and every module is on.
"""

import re
import uuid
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Annotated, Final

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.shared.registries import get_registry

if TYPE_CHECKING:
    from app.core.resources import AppResources

MODULE_FLAG_PREFIX: Final = "module."
_FLAG_KEY = re.compile(r"[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*")


@dataclass(frozen=True)
class FeatureFlagDefinition:
    key: str
    default: bool

    def __post_init__(self) -> None:
        if not _FLAG_KEY.fullmatch(self.key):
            msg = f"Feature flag {self.key!r} must look like <module>.<name>"
            raise ValueError(msg)

    @property
    def gated_module(self) -> str | None:
        """The module a `module.<id>` flag switches, if this is one."""
        if self.key.startswith(MODULE_FLAG_PREFIX):
            return self.key.removeprefix(MODULE_FLAG_PREFIX)
        return None


@dataclass(frozen=True)
class Configuration:
    """The flags in effect for one organization (or the deployment), and the modules it turned
    off."""

    flags: Mapping[str, bool]
    disabled_modules: frozenset[str] = field(default_factory=frozenset)

    def flag(self, key: str) -> bool:
        """An unknown flag is off."""
        return self.flags.get(key, False)

    def module_enabled(self, module_id: str) -> bool:
        if module_id in self.disabled_modules:
            return False
        return self.flags.get(f"{MODULE_FLAG_PREFIX}{module_id}", True)


def default_configuration(definitions: Mapping[str, FeatureFlagDefinition]) -> Configuration:
    return Configuration({key: definition.default for key, definition in definitions.items()})


# `(session, resources, organization_id)`: the organization's configuration, or the deployment's
# for None. `resources` is None outside a request, which skips the cache.
type ConfigurationReader = Callable[
    [AsyncSession, AppResources | None, uuid.UUID | None], Awaitable[Configuration]
]


@dataclass(frozen=True)
class ConfigurationSource:
    definitions: Mapping[str, FeatureFlagDefinition]
    reader: ConfigurationReader | None = None
    resources: AppResources | None = None

    async def for_organization(
        self, session: AsyncSession, organization_id: uuid.UUID | None
    ) -> Configuration:
        if self.reader is None:
            return default_configuration(self.definitions)
        return await self.reader(session, self.resources, organization_id)

    def gates(self, module_id: str) -> bool:
        """Whether the module can be switched off."""
        return f"{MODULE_FLAG_PREFIX}{module_id}" in self.definitions


def get_configuration(request: Request) -> ConfigurationSource:
    registry = get_registry(request.app)
    return ConfigurationSource(
        registry.feature_flags, registry.configuration_reader, request.app.state.resources
    )


ConfigurationDependency = Annotated[ConfigurationSource, Depends(get_configuration)]
