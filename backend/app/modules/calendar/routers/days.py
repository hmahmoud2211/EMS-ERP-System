"""The days of a work calendar: `/calendar-days` (D-093), to shade a month and count its days."""

import uuid
from typing import Annotated, Final

from fastapi import APIRouter, Depends, Query, Request

from app.core.database import DbSession
from app.modules.calendar.routers.common import TAGS, CanView
from app.modules.calendar.schemas.days import CalendarDays
from app.modules.calendar.services.calendar_views import days_of
from app.shared.registries import get_registry
from app.shared.schemas.period import Period, period_of

router = APIRouter(prefix="/calendar-days", tags=TAGS)
MAX_DAYS: Final = 366


@router.get("", name="calendar_list_days")
async def list_days(
    session: DbSession,
    access: CanView,
    request: Request,
    period: Annotated[Period, Depends(period_of(MAX_DAYS))],
    work_calendar_id: Annotated[
        uuid.UUID | None, Query(description="Without one: the calendar the caller's branch uses")
    ] = None,
) -> CalendarDays:
    """Every day of the period: worked, half a holiday, a holiday, or off."""
    return await days_of(session, get_registry(request.app), access, period, work_calendar_id)
