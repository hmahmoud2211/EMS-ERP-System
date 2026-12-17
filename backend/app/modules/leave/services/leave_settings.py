"""Which month begins the organization's leave year (D-107)."""

import uuid
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import AccessContext
from app.modules.leave.exceptions import LeaveError, leave_error
from app.modules.leave.models import LeaveSettings
from app.modules.leave.repositories.ledger import LedgerRepository
from app.modules.leave.schemas.settings import (
    LeaveSettingsRead,
    LeaveSettingsUpdate,
    LeaveYearRead,
)
from app.modules.leave.services.setup import clock_of, lock_setup, settings_row
from app.shared.services.records import organization_wide_scope


async def read_settings(
    session: AsyncSession, organization_id: uuid.UUID, now: datetime
) -> LeaveSettingsRead:
    clock = await clock_of(session, organization_id, now)
    return LeaveSettingsRead(
        year_start_month=clock.start_month,
        is_locked=await LedgerRepository(session, organization_id).any(),
        current_year=LeaveYearRead(starts_on=clock.year.start, ends_on=clock.year.end),
    )


async def replace_settings(
    session: AsyncSession, access: AccessContext, payload: LeaveSettingsUpdate, now: datetime
) -> LeaveSettingsRead:
    """`409` once the ledger has an entry: what it gave was for the year as it was."""
    organization_id = organization_wide_scope(access).organization_id
    await lock_setup(session, organization_id)
    current = await read_settings(session, organization_id, now)
    if payload.year_start_month != current.year_start_month:
        if current.is_locked:
            raise leave_error(LeaveError.YEAR_IN_USE)
        row = await settings_row(session, organization_id)
        if row is None:
            row = LeaveSettings(id=uuid.uuid7(), organization_id=organization_id)
            session.add(row)
        row.year_start_month = payload.year_start_month
        row.closed_through = None
        await session.commit()
    return await read_settings(session, organization_id, now)
