"""Which month begins the leave year: `/api/v1/leave-settings` (D-107)."""

from fastapi import APIRouter

from app.core.database import DbSession
from app.modules.leave.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanManagePolicies,
    CanView,
    Now,
)
from app.modules.leave.schemas.settings import LeaveSettingsRead, LeaveSettingsUpdate
from app.modules.leave.services.leave_settings import read_settings, replace_settings

router = APIRouter(prefix="/leave-settings", tags=TAGS)


@router.get("", name="leave_get_settings")
async def get_settings(session: DbSession, access: CanView, now: Now) -> LeaveSettingsRead:
    """Until the organization chooses, it begins in January."""
    return await read_settings(session, access.organization_id, now)


@router.put("", name="leave_update_settings", responses=CONFLICT_RESPONSES)
async def update_settings(
    payload: LeaveSettingsUpdate, session: DbSession, access: CanManagePolicies, now: Now
) -> LeaveSettingsRead:
    """`409 leave.year_in_use` once days were given or taken by it."""
    return await replace_settings(session, access, payload, now)
