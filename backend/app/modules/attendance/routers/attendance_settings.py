"""How the organization counts attendance: `/api/v1/attendance-settings` (D-104)."""

from fastapi import APIRouter

from app.core.database import DbSession
from app.modules.attendance.routers.common import TAGS, CanManagePolicies, CanView
from app.modules.attendance.schemas.settings import (
    AttendanceSettingsRead,
    AttendanceSettingsUpdate,
)
from app.modules.attendance.services.attendance_settings import replace_settings, settings_of

router = APIRouter(prefix="/attendance-settings", tags=TAGS)


@router.get("", name="attendance_get_settings")
async def get_settings(session: DbSession, access: CanView) -> AttendanceSettingsRead:
    """Until the organization chooses, no grace is given and no absence recorded."""
    return await settings_of(session, access.organization_id)


@router.put("", name="attendance_update_settings")
async def update_settings(
    payload: AttendanceSettingsUpdate, session: DbSession, access: CanManagePolicies
) -> AttendanceSettingsRead:
    """For the days still to be recorded or closed. The others stay as they are, unless they are
    recalculated."""
    return await replace_settings(session, access, payload)
