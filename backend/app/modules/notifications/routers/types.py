"""The organization's settings of each notification type: `/notification-types` (D-091)."""

from fastapi import APIRouter, Request

from app.core.database import DbSession
from app.modules.notifications.routers.common import TAGS, CanManageTypes
from app.modules.notifications.schemas.type_settings import TypeSettingRead, TypeSettingWrite
from app.modules.notifications.services.type_settings import TypeSettingService
from app.shared.registries import get_registry

router = APIRouter(prefix="/notification-types", tags=TAGS)


@router.get("", name="notifications_list_types")
async def list_types(
    session: DbSession, access: CanManageTypes, request: Request
) -> list[TypeSettingRead]:
    """Every installed type, with the organization's choices or the type's defaults."""
    types = get_registry(request.app).notifications
    return await TypeSettingService(session, access, types).overview()


@router.put("/{type_code}", name="notifications_save_type")
async def save_type(
    type_code: str,
    payload: TypeSettingWrite,
    session: DbSession,
    access: CanManageTypes,
    request: Request,
) -> TypeSettingRead:
    types = get_registry(request.app).notifications
    return await TypeSettingService(session, access, types).save(type_code, payload)
