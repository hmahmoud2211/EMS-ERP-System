"""Which day begins a week: `/api/v1/timesheet-settings` (D-109)."""

from fastapi import APIRouter

from app.core.database import DbSession
from app.modules.timesheets.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanManageActivities,
    CanView,
    Now,
)
from app.modules.timesheets.schemas.settings import TimesheetSettingsRead, TimesheetSettingsUpdate
from app.modules.timesheets.services.timesheet_settings import read_settings, replace_settings

router = APIRouter(prefix="/timesheet-settings", tags=TAGS)


@router.get("", name="timesheets_get_settings")
async def get_settings(session: DbSession, access: CanView, now: Now) -> TimesheetSettingsRead:
    """Until the organization chooses, a week begins on Sunday."""
    return await read_settings(session, access.organization_id, now)


@router.put("", name="timesheets_update_settings", responses=CONFLICT_RESPONSES)
async def update_settings(
    payload: TimesheetSettingsUpdate, session: DbSession, access: CanManageActivities, now: Now
) -> TimesheetSettingsRead:
    """`409 timesheets.week_in_use` once there is a sheet."""
    return await replace_settings(session, access, payload, now)
