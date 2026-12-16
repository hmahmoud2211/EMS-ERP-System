"""Overtime that employees ask for: `/api/v1/overtime-requests` (D-104). No rate is kept here: what
it is worth is payroll's."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.modules.approvals.interface import EmployeeRequestRepository
from app.modules.attendance.models import OvertimeRequest
from app.modules.attendance.repositories.specs import OVERTIME_SPEC
from app.modules.attendance.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanView,
    Now,
    Own,
)
from app.modules.attendance.schemas.requests import (
    AttendanceRequestCancel,
    OvertimeRequestCreate,
    OvertimeRequestListItem,
    OvertimeRequestRead,
    OvertimeRequestResubmit,
)
from app.modules.attendance.services.overtime import OvertimeService
from app.modules.attendance.services.own import own_scope
from app.modules.attendance.services.request_views import RequestViews
from app.shared.http import set_location
from app.shared.registries import get_registry
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency
from app.shared.services.scope import OrgScope

router = APIRouter(tags=TAGS)
list_query = ListQueryDependency(OVERTIME_SPEC)
OVERTIME = "/overtime-requests"
ITEM = f"{OVERTIME}/{{request_id}}"


def _service(session: DbSession, member: Own, now: Now, request: Request) -> OvertimeService:
    return OvertimeService(session, get_registry(request.app), member, now)


Service = Annotated[OvertimeService, Depends(_service)]


async def _listed(
    session: DbSession, scope: OrgScope, query: ListQuery
) -> ListResponse[OvertimeRequestListItem]:
    requests = EmployeeRequestRepository(session, OvertimeRequest, scope.organization_id)
    page = await requests.page_in(scope, query)
    views = RequestViews(session, scope.organization_id)
    return listed(page, await views.overtime(page.items))


@router.get(
    OVERTIME, name="attendance_list_overtime_requests", openapi_extra=list_query.openapi_extra
)
async def list_overtime_requests(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[OvertimeRequestListItem]:
    """Of the employees in reach. Those one is asked to approve are in the approval inbox."""
    return await _listed(session, access.scope, query)


@router.get(
    f"/me{OVERTIME}",
    name="attendance_list_own_overtime_requests",
    openapi_extra=list_query.openapi_extra,
)
async def list_own_overtime_requests(
    session: DbSession, member: Own, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[OvertimeRequestListItem]:
    _, scope = await own_scope(session, member)
    return await _listed(session, scope, query)


@router.post(
    OVERTIME,
    name="attendance_create_overtime_request",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_overtime_request(
    payload: OvertimeRequestCreate,
    session: DbSession,
    service: Service,
    request: Request,
    response: Response,
) -> OvertimeRequestRead:
    """For a day of one's own, passed or to come. It counts once it is approved, as far as it was
    worked beyond the plan; once the day is closed, nobody asks for more than that."""
    overtime = await service.create(payload)
    set_location(request, response, "attendance_get_overtime_request", request_id=overtime.id)
    return await RequestViews(session, service.organization_id).overtime_request(overtime)


@router.get(ITEM, name="attendance_get_overtime_request")
async def get_overtime_request(
    request_id: uuid.UUID, session: DbSession, service: Service
) -> OvertimeRequestRead:
    """One's own, of an employee in reach, or one to approve."""
    overtime = await service.get(request_id)
    return await RequestViews(session, service.organization_id).overtime_request(overtime)


@router.post(
    f"{ITEM}/actions/resubmit",
    name="attendance_resubmit_overtime_request",
    responses=CONFLICT_RESPONSES,
)
async def resubmit_overtime_request(
    request_id: uuid.UUID,
    payload: OvertimeRequestResubmit,
    session: DbSession,
    service: Service,
) -> OvertimeRequestRead:
    """One that was returned, for other minutes or with a better reason."""
    overtime = await service.resubmit(request_id, payload)
    return await RequestViews(session, service.organization_id).overtime_request(overtime)


@router.post(
    f"{ITEM}/actions/cancel",
    name="attendance_cancel_overtime_request",
    responses=CONFLICT_RESPONSES,
)
async def cancel_overtime_request(
    request_id: uuid.UUID,
    payload: AttendanceRequestCancel,
    session: DbSession,
    service: Service,
) -> OvertimeRequestRead:
    """Once returned, or in review where the workflow allows it."""
    overtime = await service.cancel(request_id, payload)
    return await RequestViews(session, service.organization_id).overtime_request(overtime)
