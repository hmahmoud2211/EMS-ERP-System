"""Timesheets that were sent: `/api/v1/timesheets`, and who sent one: `/timesheet-board`
(D-109)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from app.core.database import DbSession
from app.modules.employees.interface import EMPLOYED_SPEC
from app.modules.timesheets.repositories.specs import TIMESHEET_SPEC
from app.modules.timesheets.repositories.timesheets import TimesheetRepository
from app.modules.timesheets.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanReopen,
    CanView,
    Now,
    Own,
)
from app.modules.timesheets.schemas.sheets import (
    TimesheetBoardItem,
    TimesheetListItem,
    TimesheetRead,
    TimesheetReopen,
    TimesheetSubmit,
    TimesheetWithdraw,
)
from app.modules.timesheets.services.board import board
from app.modules.timesheets.services.reopening import reopen
from app.modules.timesheets.services.timesheets import TimesheetService
from app.modules.timesheets.services.views import TimesheetViews
from app.shared.registries import get_registry
from app.shared.schemas.fields import Day
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(tags=TAGS)
list_query = ListQueryDependency(TIMESHEET_SPEC)
board_query = ListQueryDependency(EMPLOYED_SPEC, besides=("date", "missing"))
TIMESHEETS = "/timesheets"
ITEM = f"{TIMESHEETS}/{{timesheet_id}}"


def _service(session: DbSession, member: Own, now: Now, request: Request) -> TimesheetService:
    return TimesheetService(session, get_registry(request.app), member, now)


Service = Annotated[TimesheetService, Depends(_service)]


@router.get(TIMESHEETS, name="timesheets_list_weeks", openapi_extra=list_query.openapi_extra)
async def list_timesheets(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[TimesheetListItem]:
    """Those that the employees in reach sent, drafts left out. Those one is asked to approve are
    in the approval inbox."""
    page = await TimesheetRepository(session, access.organization_id).sent_in(access.scope, query)
    return listed(page, await TimesheetViews(session, access.organization_id).items(page.items))


@router.get(
    "/timesheet-board", name="timesheets_get_board", openapi_extra=board_query.openapi_extra
)
async def get_board(
    session: DbSession,
    access: CanView,
    query: Annotated[ListQuery, Depends(board_query)],
    date: Annotated[Day, Query(description="Any day of the week")],
    missing: Annotated[bool, Query(description="Only those who haven't sent a sheet")] = False,
) -> ListResponse[TimesheetBoardItem]:
    """Everyone in reach who was employed that week, each with the sheet they sent for it."""
    page, items = await board(session, access.scope, query, date, missing=missing)
    return listed(page, items)


@router.get(ITEM, name="timesheets_get_week")
async def get_timesheet(timesheet_id: uuid.UUID, service: Service) -> TimesheetRead:
    """One's own, one that an employee in reach sent, or one to approve."""
    sheet = await service.get(timesheet_id)
    return await TimesheetViews(service.session, service.organization_id).sheet(sheet)


@router.post(f"{ITEM}/actions/submit", name="timesheets_submit_week", responses=CONFLICT_RESPONSES)
async def submit_timesheet(
    timesheet_id: uuid.UUID, payload: TimesheetSubmit, service: Service
) -> TimesheetRead:
    """Sends one's own for approval, for the first time or again."""
    sheet = await service.submit(timesheet_id, payload)
    return await TimesheetViews(service.session, service.organization_id).sheet(sheet)


@router.post(
    f"{ITEM}/actions/withdraw", name="timesheets_withdraw_week", responses=CONFLICT_RESPONSES
)
async def withdraw_timesheet(
    timesheet_id: uuid.UUID, payload: TimesheetWithdraw, service: Service
) -> TimesheetRead:
    """Before it is decided, as its workflow allows. It is a draft again."""
    sheet = await service.withdraw(timesheet_id, payload)
    return await TimesheetViews(service.session, service.organization_id).sheet(sheet)


@router.post(f"{ITEM}/actions/reopen", name="timesheets_reopen_week", responses=CONFLICT_RESPONSES)
async def reopen_timesheet(
    timesheet_id: uuid.UUID, payload: TimesheetReopen, session: DbSession, access: CanReopen
) -> TimesheetRead:
    """An approved one of an employee in reach, with the reason: it is their draft again, and has
    to be approved once more. Never one's own."""
    sheet = await reopen(session, access, timesheet_id, payload)
    return await TimesheetViews(session, access.organization_id).sheet(sheet)
