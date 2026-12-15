"""The holidays of a work calendar (D-093). The organization enters them: none is built in.

They change one at a time with the calendars, so none is added to a calendar being deleted.
"""

import uuid
from datetime import timedelta
from typing import Any, Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.core.permissions import AccessContext
from app.modules.calendar.models import PublicHoliday
from app.modules.calendar.models.work_calendars import HOLIDAY_MAX_DAYS
from app.modules.calendar.repositories.work_calendars import WorkCalendarRepository
from app.modules.calendar.schemas.work_calendars import HolidayCreate, HolidayUpdate
from app.modules.calendar.services.work_calendars import start_change
from app.shared.services.integrity import guarded_write
from app.shared.services.query import ListQuery, Page
from app.shared.services.records import apply, ensure_named, found, merged
from app.shared.services.versioning import ensure_version

_NAMES: Final = ("name_en", "name_ar")
_DAYS: Final = ("starts_on", "ends_on", "is_half_day")
# One holiday per calendar starts on a date.
_FIELDS: Final = {"uq_public_holidays_work_calendar_id_starts_on": "starts_on"}


class HolidayService:
    def __init__(
        self, session: AsyncSession, access: AccessContext, calendar_id: uuid.UUID
    ) -> None:
        self.session = session
        self.access = access
        self.calendar_id = calendar_id
        self.repository = WorkCalendarRepository(session, access.organization_id)

    async def page(self, query: ListQuery) -> Page[PublicHoliday]:
        found(await self.repository.get(self.calendar_id))
        return await self.repository.holidays(self.calendar_id, query)

    async def create(self, payload: HolidayCreate) -> PublicHoliday:
        await start_change(self.session, self.access)
        calendar = found(await self.repository.get(self.calendar_id))
        values = payload.model_dump()
        values["ends_on"] = values["ends_on"] or values["starts_on"]
        ensure_named(values, *_NAMES)
        _check_days(values)
        holiday = PublicHoliday(
            id=uuid.uuid7(),
            organization_id=calendar.organization_id,
            work_calendar_id=calendar.id,
            **values,
        )
        async with guarded_write(self.session, _FIELDS):
            self.repository.add(holiday)
        await self.session.commit()
        return holiday

    async def update(self, holiday_id: uuid.UUID, payload: HolidayUpdate) -> PublicHoliday:
        await start_change(self.session, self.access)
        holiday = found(await self.repository.holiday(self.calendar_id, holiday_id))
        ensure_version(holiday.version, payload.version)
        changes = payload.changes()
        ensure_named(merged(holiday, changes, *_NAMES), *_NAMES)
        _check_days(merged(holiday, changes, *_DAYS))
        async with guarded_write(self.session, _FIELDS):
            apply(holiday, changes)
        await self.session.commit()
        await self.session.refresh(holiday)
        return holiday

    async def delete(self, holiday_id: uuid.UUID) -> None:
        await start_change(self.session, self.access)
        await self.session.delete(
            found(await self.repository.holiday(self.calendar_id, holiday_id))
        )
        await self.session.commit()


def _check_days(values: dict[str, Any]) -> None:
    """From its first day to its last, a month at most; half a holiday is on one day."""
    first, last = values["starts_on"], values["ends_on"]
    latest = first if values["is_half_day"] else first + timedelta(days=HOLIDAY_MAX_DAYS - 1)
    if not first <= last <= latest:
        bounds = {"min": first.isoformat(), "max": latest.isoformat()}
        detail = field_detail("ends_on", FieldErrorCode.OUT_OF_RANGE, bounds)
        raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])
