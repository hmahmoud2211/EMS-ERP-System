"""Each organization's flags and module switches, as the kernel reads them (D-074).

A flag is the organization's choice if it made one, else the deployment's, else its default. The
result is cached in Redis for a minute and forgotten when a choice changes, after the commit. If
Redis can't be reached, the database answers and the problem is logged.
"""

import json
import logging
import uuid
from collections.abc import Mapping
from typing import Final

from redis.exceptions import RedisError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.resources import AppResources
from app.modules.settings.repositories.configuration import ConfigurationRepository
from app.shared.registries import ModuleRegistry
from app.shared.services.configuration import Configuration, FeatureFlagDefinition

logger = logging.getLogger("ems.settings")

CACHE_SECONDS: Final = 60
_KEY: Final = "settings:configuration"


def cache_key(resources: AppResources, organization_id: uuid.UUID | None) -> str:
    namespace = resources.settings.rate_limit_namespace
    owner = str(organization_id) if organization_id is not None else "deployment"
    return f"{namespace}:{_KEY}:{owner}" if namespace else f"{_KEY}:{owner}"


async def load(
    session: AsyncSession,
    definitions: Mapping[str, FeatureFlagDefinition],
    organization_id: uuid.UUID | None,
) -> Configuration:
    repository = ConfigurationRepository(session)
    deployment, own = await repository.flag_choices(organization_id)
    flags = {
        key: own.get(key, deployment.get(key, definition.default))
        for key, definition in definitions.items()
    }
    disabled = frozenset[str]()
    if organization_id is not None:
        disabled = await repository.switched_off(organization_id)
    return Configuration(flags, disabled)


def _encode(configuration: Configuration) -> str:
    return json.dumps(
        {"flags": dict(configuration.flags), "off": sorted(configuration.disabled_modules)}
    )


def _decode(raw: str | bytes, definitions: Mapping[str, FeatureFlagDefinition]) -> Configuration:
    """A flag added since the value was cached has its default."""
    data = json.loads(raw)
    flags = {key: data["flags"].get(key, item.default) for key, item in definitions.items()}
    return Configuration(flags, frozenset(data["off"]))


class CachedConfiguration:
    """The kernel's `ConfigurationReader`."""

    def __init__(self, registry: ModuleRegistry) -> None:
        self.registry = registry

    async def __call__(
        self,
        session: AsyncSession,
        resources: AppResources | None,
        organization_id: uuid.UUID | None,
    ) -> Configuration:
        definitions = self.registry.feature_flags
        if resources is None:
            return await load(session, definitions, organization_id)
        key = cache_key(resources, organization_id)
        try:
            cached = await resources.redis.get(key)
        except RedisError:
            logger.warning("Configuration cache unavailable")
            return await load(session, definitions, organization_id)
        if cached is not None:
            return _decode(cached, definitions)
        configuration = await load(session, definitions, organization_id)
        try:
            await resources.redis.set(key, _encode(configuration), ex=CACHE_SECONDS)
        except RedisError:
            logger.warning("Configuration cache unavailable")
        return configuration


async def forget(resources: AppResources, organization_id: uuid.UUID | None) -> None:
    """After a committed change: the organization's cached configuration, or every one for a
    deployment-wide change."""
    try:
        if organization_id is not None:
            await resources.redis.delete(cache_key(resources, organization_id))
            return
        pattern = cache_key(resources, None).removesuffix("deployment") + "*"
        async for key in resources.redis.scan_iter(match=pattern, count=500):
            await resources.redis.delete(key)
    except RedisError:
        logger.error("Configuration cache not cleared; it expires within a minute")
