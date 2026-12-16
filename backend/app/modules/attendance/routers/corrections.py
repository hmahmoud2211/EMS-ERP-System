"""Corrections that employees ask for: `/api/v1/attendance-corrections` (D-104)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.modules.approvals.interface import EmployeeRequestRepository
from app.modules.attendance.models import AttendanceCorrection
from app.modules.attendance.repositories.specs import CORRECTION_SPEC
from app.modules.attendance.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanView,
    Now,
    Own,
)
from app.modules.attendance.schemas.requests import (
    AttendanceCorrectionCreate,
    AttendanceCorrectionListItem,
    AttendanceCorrectionRead,
    AttendanceCorrectionResubmit,
    AttendanceRequestCancel,
)
from app.modules.attendance.services.corrections import CorrectionService
from app.modules.attendance.services.own import own_scope
from app.modules.attendance.services.request_views import RequestViews
from app.shared.http import set_location
from app.shared.registries import get_registry
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency
from app.shared.services.scope import OrgScope

router = APIRouter(tags=TAGS)
list_query = ListQueryDependency(CORRECTION_SPEC)
CORRECTIONS = "/attendance-corrections"
ITEM = f"{CORRECTIONS}/{{correction_id}}"


def _service(session: DbSession, member: Own, now: Now, request: Request) -> CorrectionService:
    return CorrectionService(session, get_registry(request.app), member, now)


Service = Annotated[CorrectionService, Depends(_service)]


async def _listed(
    session: DbSession, scope: OrgScope, query: ListQuery
) -> ListResponse[AttendanceCorrectionListItem]:
    corrections = EmployeeRequestRepository(session, AttendanceCorrection, scope.organization_id)
    page = await corrections.page_in(scope, query)
    views = RequestViews(session, scope.organization_id)
    return listed(page, await views.corrections(page.items))


@router.get(CORRECTIONS, name="attendance_list_corrections", openapi_extra=list_query.openapi_extra)
async def list_corrections(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[AttendanceCorrectionListItem]:
    """Of the employees in reach, what HR entered included. Those one is asked to approve are in
    the approval inbox."""
    return await _listed(session, access.scope, query)


@router.get(
    f"/me{CORRECTIONS}",
    name="attendance_list_own_corrections",
    openapi_extra=list_query.openapi_extra,
)
async def list_own_corrections(
    session: DbSession, member: Own, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[AttendanceCorrectionListItem]:
    _, scope = await own_scope(session, member)
    return await _listed(session, scope, query)


@router.post(
    CORRECTIONS,
    name="attendance_create_correction",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_correction(
    payload: AttendanceCorrectionCreate,
    session: DbSession,
    service: Service,
    request: Request,
    response: Response,
) -> AttendanceCorrectionRead:
    """Asks for the stays a day of one's own should have. It goes through the approval engine, and
    the day changes once it is approved. `409 attendance.day_still_open` before the day is over."""
    correction = await service.create(payload)
    set_location(request, response, "attendance_get_correction", correction_id=correction.id)
    return await RequestViews(session, service.organization_id).correction(correction)


@router.get(ITEM, name="attendance_get_correction")
async def get_correction(
    correction_id: uuid.UUID, session: DbSession, service: Service
) -> AttendanceCorrectionRead:
    """One's own, of an employee in reach, or one to approve."""
    correction = await service.get(correction_id)
    return await RequestViews(session, service.organization_id).correction(correction)


@router.post(
    f"{ITEM}/actions/resubmit", name="attendance_resubmit_correction", responses=CONFLICT_RESPONSES
)
async def resubmit_correction(
    correction_id: uuid.UUID,
    payload: AttendanceCorrectionResubmit,
    session: DbSession,
    service: Service,
) -> AttendanceCorrectionRead:
    """One that was returned, with what it asks for now."""
    correction = await service.resubmit(correction_id, payload)
    return await RequestViews(session, service.organization_id).correction(correction)


@router.post(
    f"{ITEM}/actions/cancel", name="attendance_cancel_correction", responses=CONFLICT_RESPONSES
)
async def cancel_correction(
    correction_id: uuid.UUID,
    payload: AttendanceRequestCancel,
    session: DbSession,
    service: Service,
) -> AttendanceCorrectionRead:
    """Once returned, or in review where the workflow allows it."""
    correction = await service.cancel(correction_id, payload)
    return await RequestViews(session, service.organization_id).correction(correction)
