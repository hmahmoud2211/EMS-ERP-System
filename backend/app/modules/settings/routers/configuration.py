"""Feature flags and module switches: `/feature-flags`, `/module-settings` (D-074)."""

from fastapi import APIRouter, Path, Request

from app.core.database import DbSession
from app.core.resources import Resources
from app.modules.settings.routers.common import TAGS, CanManageFlags, CanManageModules, CanView
from app.modules.settings.schemas.configuration import (
    FeatureFlagChoice,
    FeatureFlagRead,
    ModuleSettingRead,
    ModuleSwitch,
)
from app.modules.settings.services.flags import FeatureFlagService
from app.modules.settings.services.modules import ModuleSettingService
from app.shared.registries import get_registry

router = APIRouter(tags=TAGS)
FlagKey = Path(pattern=r"^[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*$", examples=["auth.biometric_unlock"])


@router.get("/feature-flags", name="settings_list_feature_flags")
async def list_feature_flags(
    session: DbSession, access: CanView, request: Request, resources: Resources
) -> list[FeatureFlagRead]:
    """Every flag, with its default, the deployment's and the organization's choices."""
    registry = get_registry(request.app)
    return await FeatureFlagService(session, access, registry, resources).list()


@router.put("/feature-flags/{flag_key}", name="settings_update_feature_flag")
async def choose_feature_flag(
    payload: FeatureFlagChoice,
    session: DbSession,
    access: CanManageFlags,
    *,
    request: Request,
    resources: Resources,
    flag_key: str = FlagKey,
) -> FeatureFlagRead:
    """The active organization's choice; `null` falls back to the deployment's."""
    service = FeatureFlagService(session, access, get_registry(request.app), resources)
    return await service.choose(flag_key, payload.enabled)


@router.put(
    "/feature-flags/{flag_key}/deployment-default",
    name="settings_update_feature_flag_default",
)
async def choose_feature_flag_default(
    payload: FeatureFlagChoice,
    session: DbSession,
    access: CanManageFlags,
    *,
    request: Request,
    resources: Resources,
    flag_key: str = FlagKey,
) -> FeatureFlagRead:
    """The choice every organization inherits; needs an `all` grant. `null` restores the
    default."""
    service = FeatureFlagService(session, access, get_registry(request.app), resources)
    return await service.choose_for_deployment(flag_key, payload.enabled)


@router.get("/module-settings", name="settings_list_module_settings")
async def list_module_settings(
    session: DbSession, access: CanView, request: Request, resources: Resources
) -> list[ModuleSettingRead]:
    """Every installed module, whether it can be switched off, and whether it is available."""
    registry = get_registry(request.app)
    return await ModuleSettingService(session, access, registry, resources).list()


@router.put("/module-settings/{module_id}", name="settings_update_module_setting")
async def switch_module(
    module_id: str,
    payload: ModuleSwitch,
    session: DbSession,
    access: CanManageModules,
    *,
    request: Request,
    resources: Resources,
) -> ModuleSettingRead:
    """Platform modules can't be switched off (`422 settings.module_not_switchable`)."""
    service = ModuleSettingService(session, access, get_registry(request.app), resources)
    return await service.switch(module_id, payload.enabled)
