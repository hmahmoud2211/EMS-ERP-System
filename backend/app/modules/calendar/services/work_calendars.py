"""Work calendars (D-093): the organization's working week, per branch where it differs.

They are the whole organization's, so changing them needs an organization-wide grant. Changes run
one at a time, since "one default" and "one calendar per branch" depend on several rows at once.
"""

import uuid
from datetime import UTC, datetime
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, ErrorCode
from app.core.permissions import AccessContext
from app.modules.calendar.exceptions import CalendarError, calendar_error
from app.modules.calendar.models import WorkCalendar
from app.modules.calendar.repositories.work_calendars import WorkCalendarRepository
from app.modules.calendar.schemas.work_calendars import WorkCalendarCreate, WorkCalendarUpdate
from app.modules.calendar.services.calendar_parts import CalendarParts, check_week
from app.shared.schemas.base import ActionRequest
from app.shared.services.integrity import delete_unreferenced
from app.shared.services.locks import lock_for_transaction
from app.shared.services.query import ListQuery, Page
from app.shared.services.records import apply, ensure_named, found, merged, organization_wide_scope
from app.shared.services.versioning import ensure_version

_NAMES: Final = ("name_en", "name_ar")
_PARTS: Final = ("days", "branch_ids")


async def start_change(session: AsyncSession, access: AccessContext) -> None:
    """Before any change of the organization's calendars or their holidays."""
    organization_wide_scope(access)
    await lock_for_transaction(session, "calendar.work_calendars", access.organization_id)


class WorkCalendarService:
    def __init__(self, session: AsyncSession, access: AccessContext) -> None:
        self.session = session
        self.access = access
        self.organization_id = access.organization_id
        self.repository = WorkCalendarRepository(session, access.organization_id)

    async def page(self, query: ListQuery) -> Page[WorkCalendar]:
        return await self.repository.page(query)

    async def get(self, calendar_id: uuid.UUID) -> WorkCalendar:
        return found(await self.repository.get(calendar_id))

    async def create(self, payload: WorkCalendarCreate) -> WorkCalendar:
        await start_change(self.session, self.access)
        values = payload.model_dump(exclude=set(_PARTS))
        ensure_named(values, *_NAMES)
        check_week(payload.days)
        calendar = WorkCalendar(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            is_default=await self.repository.default() is None,
            **values,
        )
        self.repository.add(calendar)
        await self.session.flush()  # Before its parts, which refer to it.
        parts = CalendarParts(self.session, self.organization_id, calendar.id)
        await parts.set_week(payload.days)
        await parts.set_branches(payload.branch_ids)
        return await self._committed(calendar)

    async def update(self, calendar_id: uuid.UUID, payload: WorkCalendarUpdate) -> WorkCalendar:
        await start_change(self.session, self.access)
        calendar = await self._to_change(calendar_id, payload.version)
        changes = {name: value for name, value in payload.changes().items() if name not in _PARTS}
        ensure_named(merged(calendar, changes, *_NAMES), *_NAMES)
        parts = CalendarParts(self.session, self.organization_id, calendar.id)
        if payload.days is not None:
            check_week(payload.days)
            await parts.set_week(payload.days)
        if payload.branch_ids is not None:
            await parts.set_branches(payload.branch_ids)
        apply(calendar, changes)
        # Its week and branches are child rows: touching the calendar bumps its version as well.
        calendar.updated_at = datetime.now(UTC)
        return await self._committed(calendar)

    async def make_default(self, calendar_id: uuid.UUID, payload: ActionRequest) -> WorkCalendar:
        await start_change(self.session, self.access)
        calendar = await self._to_change(calendar_id, payload.version)
        if calendar.is_default:
            raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
        former = await self.repository.default()
        if former is not None:
            former.is_default = False
            await self.session.flush()  # There is one at a time, also between two statements.
        calendar.is_default = True
        return await self._committed(calendar)

    async def delete(self, calendar_id: uuid.UUID) -> None:
        """With its holidays. Its branches use the default calendar from then on."""
        await start_change(self.session, self.access)
        calendar = await self.get(calendar_id)
        if calendar.is_default:
            raise calendar_error(CalendarError.DEFAULT_CALENDAR)
        await delete_unreferenced(self.session, calendar)
        await self.session.commit()

    async def _to_change(self, calendar_id: uuid.UUID, version: int) -> WorkCalendar:
        calendar = await self.get(calendar_id)
        ensure_version(calendar.version, version)
        return calendar

    async def _committed(self, calendar: WorkCalendar) -> WorkCalendar:
        await self.session.commit()
        await self.session.refresh(calendar)
        return calendar
