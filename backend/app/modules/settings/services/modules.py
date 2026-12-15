"""Switching modules on and off for the organization (MODULE_REGISTRY §1, D-074).

Only a module with a `module.<id>` flag can be switched off; platform modules are always on. A
module is available while its flag is on and the organization hasn't switched it off. The cache is
cleared after the commit.
"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import AccessContext
from app.core.resources import AppResources
from app.modules.settings.exceptions import SettingsError, settings_error
from app.modules.settings.models import ModuleSetting
from app.modules.settings.repositories.configuration import ConfigurationRepository
from app.modules.settings.schemas.configuration import ModuleSettingRead
from app.modules.settings.services.configuration import forget, load
from app.shared.registries import ModuleRegistry
from app.shared.services.configuration import MODULE_FLAG_PREFIX, Configuration
from app.shared.services.records import found, organization_wide_scope


class ModuleSettingService:
    def __init__(
        self,
        session: AsyncSession,
        access: AccessContext,
        registry: ModuleRegistry,
        resources: AppResources,
    ) -> None:
        self.session = session
        self.scope = organization_wide_scope(access)
        self.registry = registry
        self.resources = resources

    async def list(self) -> list[ModuleSettingRead]:
        current = await self._current()
        return [self._read(module_id, current) for module_id in sorted(self.registry.modules)]

    async def switch(self, module_id: str, enabled: bool) -> ModuleSettingRead:
        found(module_id if module_id in self.registry.modules else None)
        if f"{MODULE_FLAG_PREFIX}{module_id}" not in self.registry.feature_flags:
            raise settings_error(SettingsError.MODULE_NOT_SWITCHABLE)
        organization_id = self.scope.organization_id
        record = await ConfigurationRepository(self.session).switch(organization_id, module_id)
        if record is None:
            record = ModuleSetting(organization_id=organization_id, module_id=module_id)
            self.session.add(record)
        record.enabled = enabled
        await self.session.commit()
        await forget(self.resources, organization_id)
        return self._read(module_id, await self._current())

    async def _current(self) -> Configuration:
        return await load(self.session, self.registry.feature_flags, self.scope.organization_id)

    def _read(self, module_id: str, current: Configuration) -> ModuleSettingRead:
        flag = f"{MODULE_FLAG_PREFIX}{module_id}"
        return ModuleSettingRead(
            module_id=module_id,
            switchable=flag in self.registry.feature_flags,
            flag_enabled=current.flags.get(flag, True),
            switched_off=module_id in current.disabled_modules,
            enabled=current.module_enabled(module_id),
        )
