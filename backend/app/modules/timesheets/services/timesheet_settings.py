"""Which day begins an organization's weeks (D-109)."""

import uuid
from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import AccessContext
from app.modules.organizations.interface import Organization
from app.modules.timesheets.exceptions import TimesheetError, timesheet_error
from app.modules.timesheets.models import TimesheetSettings
from app.modules.timesheets.repositories.timesheets import TimesheetRepository
from app.modules.timesheets.schemas.settings import (
    TimesheetSettingsRead,
    TimesheetSettingsUpdate,
    WeekRead,
)
from app.modules.timesheets.services.setup import lock_setup, settings_row, week_start_of
from app.modules.timesheets.weeks import week_of
from app.shared.services.records import organization_wide_scope


async def read_settings(
    session: AsyncSession, organization_id: uuid.UUID, now: datetime
) -> TimesheetSettingsRead:
    week_start = await week_start_of(session, organization_id)
    organization = await session.get_one(Organization, organization_id)
    week = week_of(now.astimezone(ZoneInfo(organization.timezone)).date(), week_start)
    return TimesheetSettingsRead(
        week_start=week_start,
        is_locked=await TimesheetRepository(session, organization_id).any(),
        current_week=WeekRead(starts_on=week.start, ends_on=week.end),
    )


async def replace_settings(
    session: AsyncSession, access: AccessContext, payload: TimesheetSettingsUpdate, now: datetime
) -> TimesheetSettingsRead:
    """`409` once there is a sheet: another first day would cut through its week."""
    organization_id = organization_wide_scope(access).organization_id
    await lock_setup(session, organization_id)
    current = await read_settings(session, organization_id, now)
    if payload.week_start != current.week_start:
        if current.is_locked:
            raise timesheet_error(TimesheetError.WEEK_IN_USE)
        row = await settings_row(session, organization_id)
        if row is None:
            row = TimesheetSettings(id=uuid.uuid7(), organization_id=organization_id)
            session.add(row)
        row.week_start = payload.week_start
        await session.commit()
    return await read_settings(session, organization_id, now)
