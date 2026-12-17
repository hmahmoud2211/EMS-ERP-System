"""Leave that HR enters, `/api/v1/leave-entries`, and who is away, `/api/v1/leave-calendar`
(D-107)."""

from typing import Annotated, Final

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.modules.leave.repositories.requests import LeaveRequestRepository
from app.modules.leave.repositories.specs import CALENDAR_SPEC
from app.modules.leave.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanManageRequests,
    CanViewCalendar,
    Now,
)
from app.modules.leave.schemas.requests import (
    LeaveCalendarEntry,
    LeaveEntryCreate,
    LeaveRequestRead,
)
from app.modules.leave.services.entries import LeaveEntryService
from app.modules.leave.services.views import LeaveViews
from app.shared.http import set_location
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.schemas.period import Period, period_of
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(tags=TAGS)


def _service(session: DbSession, access: CanManageRequests, now: Now) -> LeaveEntryService:
    return LeaveEntryService(session, access, now)


Service = Annotated[LeaveEntryService, Depends(_service)]
calendar_query = ListQueryDependency(CALENDAR_SPEC, besides=("start_date", "end_date"))
# Two months, and the days around them that a month's page shows.
MAX_DAYS: Final = 92


@router.post(
    "/leave-entries",
    name="leave_enter_leave",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def enter_leave(
    payload: LeaveEntryCreate, service: Service, request: Request, response: Response
) -> LeaveRequestRead:
    """Leave of somebody else, such as after a call in the morning. It counts at once, with no
    approval, and the employee is told. `403 leave.own_leave` for one's own."""
    leave = await service.enter(payload)
    set_location(request, response, "leave_get_request", leave_request_id=leave.id)
    views = LeaveViews(service.session, service.organization_id)
    return await views.request(leave, service.access)


@router.get(
    "/leave-calendar", name="leave_get_calendar", openapi_extra=calendar_query.openapi_extra
)
async def get_calendar(
    session: DbSession,
    access: CanViewCalendar,
    period: Annotated[Period, Depends(period_of(MAX_DAYS))],
    query: Annotated[ListQuery, Depends(calendar_query)],
) -> ListResponse[LeaveCalendarEntry]:
    """Who of the employees in reach is away on any of those days, or asked to be. Never what
    for."""
    requests = LeaveRequestRepository(session, access.organization_id)
    page = await requests.away_in(access.scope, period, query)
    return listed(page, await LeaveViews(session, access.organization_id).away(page.items))
