"""How the organization counts attendance (D-104)."""

import uuid
from typing import Any, Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import AccessContext
from app.modules.attendance.assessment import Grace
from app.modules.attendance.models import AttendanceSettings
from app.modules.attendance.models.settings import DEFAULT_CORRECTION_DAYS, DEFAULT_OFFLINE_HOURS
from app.modules.attendance.schemas.settings import (
    AttendanceSettingsRead,
    AttendanceSettingsUpdate,
)
from app.modules.attendance.services.setup import lock_setup
from app.shared.repositories.records import RecordRepository
from app.shared.services.records import apply, organization_wide_scope

# Until the organization chooses: no grace, no absences, and no location asked for.
_DEFAULTS: Final[dict[str, Any]] = {
    "late_grace_minutes": 0,
    "early_leave_grace_minutes": 0,
    "absences_from": None,
    "correction_days": DEFAULT_CORRECTION_DAYS,
    "offline_hours": DEFAULT_OFFLINE_HOURS,
    "location_required": False,
}


async def settings_of(session: AsyncSession, organization_id: uuid.UUID) -> AttendanceSettingsRead:
    row = await RecordRepository(session, AttendanceSettings, organization_id).one()
    return AttendanceSettingsRead.model_validate(row if row is not None else _DEFAULTS)


def grace_of(settings: AttendanceSettingsRead) -> Grace:
    return Grace(settings.late_grace_minutes, settings.early_leave_grace_minutes)


async def replace_settings(
    session: AsyncSession, access: AccessContext, payload: AttendanceSettingsUpdate
) -> AttendanceSettingsRead:
    """For the days counted from now on: those recorded before stay as they are."""
    organization_id = organization_wide_scope(access).organization_id
    await lock_setup(session, organization_id)
    row = await RecordRepository(session, AttendanceSettings, organization_id).one()
    if row is None:
        row = AttendanceSettings(id=uuid.uuid7(), organization_id=organization_id)
        session.add(row)
    apply(row, payload.model_dump())
    await session.commit()
    return await settings_of(session, organization_id)
