"""The holidays of a work calendar: `/work-calendars/{id}/holidays` (D-093)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.core.database import DbSession
from app.modules.calendar.repositories.specs import HOLIDAY_SPEC
from app.modules.calendar.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanManageHolidays,
    CanView,
)
from app.modules.calendar.schemas.work_calendars import HolidayCreate, HolidayRead, HolidayUpdate
from app.modules.calendar.services.holidays import HolidayService
from app.shared.schemas.pagination import ListResponse
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/work-calendars/{work_calendar_id}/holidays", tags=TAGS)
list_query = ListQueryDependency(HOLIDAY_SPEC)
ITEM = "/{holiday_id}"


@router.get("", name="calendar_list_holidays", openapi_extra=list_query.openapi_extra)
async def list_holidays(
    work_calendar_id: uuid.UUID,
    session: DbSession,
    access: CanView,
    query: Annotated[ListQuery, Depends(list_query)],
) -> ListResponse[HolidayRead]:
    page = await HolidayService(session, access, work_calendar_id).page(query)
    return ListResponse[HolidayRead].from_page(page, HolidayRead)


@router.post(
    "",
    name="calendar_create_holiday",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_holiday(
    work_calendar_id: uuid.UUID,
    payload: HolidayCreate,
    session: DbSession,
    access: CanManageHolidays,
) -> HolidayRead:
    holiday = await HolidayService(session, access, work_calendar_id).create(payload)
    return HolidayRead.model_validate(holiday)


@router.patch(ITEM, name="calendar_update_holiday", responses=CONFLICT_RESPONSES)
async def update_holiday(
    work_calendar_id: uuid.UUID,
    holiday_id: uuid.UUID,
    payload: HolidayUpdate,
    session: DbSession,
    access: CanManageHolidays,
) -> HolidayRead:
    service = HolidayService(session, access, work_calendar_id)
    return HolidayRead.model_validate(await service.update(holiday_id, payload))


@router.delete(ITEM, name="calendar_delete_holiday", status_code=status.HTTP_204_NO_CONTENT)
async def delete_holiday(
    work_calendar_id: uuid.UUID,
    holiday_id: uuid.UUID,
    session: DbSession,
    access: CanManageHolidays,
) -> None:
    await HolidayService(session, access, work_calendar_id).delete(holiday_id)
