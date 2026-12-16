"""Attendance that HR enters: `/api/v1/attendance-entries` (D-104)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.modules.attendance.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanManageRecords,
    Now,
)
from app.modules.attendance.schemas.requests import (
    AttendanceCorrectionRead,
    AttendanceEntryCreate,
)
from app.modules.attendance.services.entries import EntryService
from app.modules.attendance.services.request_views import RequestViews
from app.shared.http import set_location

router = APIRouter(prefix="/attendance-entries", tags=TAGS)


def _service(session: DbSession, access: CanManageRecords, now: Now) -> EntryService:
    return EntryService(session, access, now)


Service = Annotated[EntryService, Depends(_service)]


@router.post(
    "",
    name="attendance_enter_attendance",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def enter_attendance(
    payload: AttendanceEntryCreate,
    session: DbSession,
    service: Service,
    request: Request,
    response: Response,
) -> AttendanceCorrectionRead:
    """The stays a day of somebody else should have. They count at once, with no approval.
    `403 attendance.own_attendance` for one's own day."""
    correction = await service.enter(payload)
    set_location(request, response, "attendance_get_correction", correction_id=correction.id)
    return await RequestViews(session, service.organization_id).correction(correction)
