"""A switched-off module's permissions answer `403 module_disabled` (MODULE_REGISTRY §1, D-074).

The check runs after the grant is found, so a caller without the permission learns nothing about the
module's state.
"""

import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

import httpx
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.permissions import AccessContext, PermissionDefinition, require_permission
from app.core.resources import AppResources
from app.main import build_registry, create_app
from app.shared.registries import ModuleRegistry
from app.shared.services.configuration import Configuration, FeatureFlagDefinition
from tests.support.access import Caller, GrantTable, install
from tests.support.api import error_code
from tests.support.http import running_client

GATED = "probes.items.view"
ALWAYS_ON = "platform.items.view"
router = APIRouter(tags=["probes"])


@router.get("/gated", name="probes_get_gated")
async def get_gated(_: Annotated[AccessContext, Depends(require_permission(GATED))]) -> None:
    return None


@router.get("/always-on", name="probes_get_always_on")
async def get_always_on(
    _: Annotated[AccessContext, Depends(require_permission(ALWAYS_ON))],
) -> None:
    return None


def _registry(grants: GrantTable, switched_off: set[uuid.UUID]) -> ModuleRegistry:
    """`probes` has a module flag; `platform` doesn't. The organizations in `switched_off` have
    switched `probes` off."""
    registry = build_registry(module_ids=())
    registry.add_permissions("probes", PermissionDefinition(GATED))
    registry.add_permissions("platform", PermissionDefinition(ALWAYS_ON))
    registry.add_feature_flags("probes", FeatureFlagDefinition("module.probes", default=True))
    registry.add_router(router)

    async def reader(
        _: AsyncSession, __: AppResources | None, organization_id: uuid.UUID | None
    ) -> Configuration:
        off = {"probes", "platform"} if organization_id in switched_off else set()
        return Configuration({"module.probes": True}, frozenset(off))

    registry.set_configuration_reader(reader)
    return install(registry, grants)


@asynccontextmanager
async def _client(settings: Settings, registry: ModuleRegistry) -> AsyncIterator[httpx.AsyncClient]:
    async with running_client(create_app(settings, registry, configure_logging=False)) as client:
        yield client


async def test_a_switched_off_module_refuses_its_permissions_in_that_organization_only(
    settings: Settings,
) -> None:
    grants = GrantTable()
    off, on = Caller(uuid.uuid7(), uuid.uuid7()), Caller(uuid.uuid7(), uuid.uuid7())
    for caller in (off, on):
        grants.grant(caller.user_id, caller.organization_id, GATED, ALWAYS_ON)
    stranger = Caller(uuid.uuid7(), off.organization_id)
    async with _client(settings, _registry(grants, {off.organization_id})) as client:
        refused = await client.get("/api/v1/gated", headers=off.headers)
        assert error_code(refused) == (403, "module_disabled")
        assert (await client.get("/api/v1/gated", headers=on.headers)).status_code == 200
        # A module without a flag can't be switched off, whatever the configuration says.
        assert (await client.get("/api/v1/always-on", headers=off.headers)).status_code == 200
        denied = await client.get("/api/v1/gated", headers=stranger.headers)
        assert error_code(denied) == (403, "permission_denied")
