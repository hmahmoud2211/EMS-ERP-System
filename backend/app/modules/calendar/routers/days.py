"""The days of a work calendar: `/calendar-days` (D-093), to shade a month and count its days."""

import uuid
from datetime import date, timedelta
from typing import Annotated, Final

from fastapi import APIRouter, Depends, Query, Request

from app.core.database import DbSession
from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.calendar.routers.common import TAGS, CanView
from app.modules.calendar.schemas.days import CalendarDays, Period
from app.modules.calendar.services.calendar_views import days_of
from app.shared.registries import get_registry

router = APIRouter(prefix="/calendar-days", tags=TAGS)
MAX_DAYS: Final = 366


def _period(
    start_date: Annotated[date, Query(description="The first day")],
    end_date: Annotated[date, Query(description=f"The last day, at most {MAX_DAYS} in all")],
) -> Period:
    latest = start_date + timedelta(days=MAX_DAYS - 1)
    if not start_date <= end_date <= latest:
        bounds = {"min": start_date.isoformat(), "max": latest.isoformat()}
        detail = field_detail("end_date", FieldErrorCode.OUT_OF_RANGE, bounds)
        raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])
    return Period(start_date, end_date)


@router.get("", name="calendar_list_days")
async def list_days(
    session: DbSession,
    access: CanView,
    request: Request,
    period: Annotated[Period, Depends(_period)],
    work_calendar_id: Annotated[
        uuid.UUID | None, Query(description="Without one: the calendar the caller's branch uses")
    ] = None,
) -> CalendarDays:
    """Every day of the period: worked, half a holiday, a holiday, or off."""
    return await days_of(session, get_registry(request.app), access, period, work_calendar_id)
