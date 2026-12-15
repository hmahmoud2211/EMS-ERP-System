"""Feature flags: what each one is, and the deployment's and the organization's choices (D-074).

An organization-wide grant chooses for its organization; the deployment's choice, which every
organization inherits, needs an `all` grant. Withdrawing a choice deletes it, so the flag falls back
to the next level. The cache is cleared after the commit.
"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import AccessContext
from app.core.resources import AppResources
from app.modules.settings.exceptions import SettingsError, settings_error
from app.modules.settings.models import FeatureFlag
from app.modules.settings.repositories.configuration import ConfigurationRepository
from app.modules.settings.schemas.configuration import FeatureFlagRead
from app.modules.settings.services.configuration import forget
from app.shared.registries import ModuleRegistry
from app.shared.services.configuration import FeatureFlagDefinition
from app.shared.services.records import found, organization_wide_scope


class FeatureFlagService:
    def __init__(
        self,
        session: AsyncSession,
        access: AccessContext,
        registry: ModuleRegistry,
        resources: AppResources,
    ) -> None:
        self.session = session
        self.scope = organization_wide_scope(access)
        self.definitions = registry.feature_flags
        self.resources = resources
        self.repository = ConfigurationRepository(session)

    async def list(self) -> list[FeatureFlagRead]:
        deployment, own = await self.repository.flag_choices(self.scope.organization_id)
        return [
            self._read(definition, deployment, own)
            for _, definition in sorted(self.definitions.items())
        ]

    async def get(self, key: str) -> FeatureFlagRead:
        definition = found(self.definitions.get(key))
        deployment, own = await self.repository.flag_choices(self.scope.organization_id)
        return self._read(definition, deployment, own)

    async def choose(self, key: str, enabled: bool | None) -> FeatureFlagRead:
        await self._store(key, enabled, deployment=False)
        return await self.get(key)

    async def choose_for_deployment(self, key: str, enabled: bool | None) -> FeatureFlagRead:
        if not self.scope.spans_all_organizations:
            raise settings_error(SettingsError.GROUP_SCOPE_REQUIRED)
        await self._store(key, enabled, deployment=True)
        return await self.get(key)

    async def _store(self, key: str, enabled: bool | None, *, deployment: bool) -> None:
        found(self.definitions.get(key))
        owner = None if deployment else self.scope.organization_id
        record = await self.repository.flag(owner, key)
        if enabled is None:
            if record is not None:
                await self.session.delete(record)
        elif record is None:
            self.session.add(FeatureFlag(organization_id=owner, key=key, enabled=enabled))
        else:
            record.enabled = enabled
        await self.session.commit()
        await forget(self.resources, owner)

    @staticmethod
    def _read(
        definition: FeatureFlagDefinition, deployment: dict[str, bool], own: dict[str, bool]
    ) -> FeatureFlagRead:
        key = definition.key
        chosen = own.get(key, deployment.get(key, definition.default))
        return FeatureFlagRead(
            key=key,
            default=definition.default,
            deployment=deployment.get(key),
            organization=own.get(key),
            enabled=chosen,
        )
