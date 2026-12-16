"""One's own attendance: `/api/v1/me/attendance` (D-104). No permission is needed (PERMISSIONS
§6.2), and no one checks in for somebody else."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.database import DbSession
from app.core.idempotency import require_idempotency_key
from app.modules.attendance.routers.common import CONFLICT_RESPONSES, TAGS, Now, Own
from app.modules.attendance.schemas.checks import CheckIn, CheckOut
from app.modules.attendance.schemas.days import AttendanceNow, EmployeeAttendanceDays
from app.modules.attendance.services.days import attendance_days
from app.modules.attendance.services.own import OwnAttendance, own_scope
from app.shared.schemas.period import Period, period_of
from app.shared.services.configuration import ConfigurationDependency

router = APIRouter(prefix="/me", tags=TAGS)


def _own(
    session: DbSession, configuration: ConfigurationDependency, member: Own, now: Now
) -> OwnAttendance:
    return OwnAttendance(session, configuration, member, now)


Mine = Annotated[OwnAttendance, Depends(_own)]
# A phone that was offline sends them again until it hears they arrived.
KEYED = [Depends(require_idempotency_key)]


@router.get("/attendance", name="attendance_get_own_attendance")
async def get_own_attendance(mine: Mine) -> AttendanceNow:
    """`404` for a member of the organization who is no employee there."""
    return await mine.state()


@router.post(
    "/attendance/actions/check-in",
    name="attendance_check_in",
    dependencies=KEYED,
    responses=CONFLICT_RESPONSES,
)
async def check_in(payload: CheckIn, mine: Mine) -> AttendanceNow:
    """It counts for the shift under way, or the one that begins within four hours, or else for the
    date it is there. As often as they come and go."""
    return await mine.check_in(payload)


@router.post(
    "/attendance/actions/check-out",
    name="attendance_check_out",
    dependencies=KEYED,
    responses=CONFLICT_RESPONSES,
)
async def check_out(payload: CheckOut, mine: Mine) -> AttendanceNow:
    """Of the day they are checked in on: until 12 hours after its planned end, or 16 after the
    check-in, whichever is later. Then only a correction completes it."""
    return await mine.check_out(payload)


@router.get("/attendance-days", name="attendance_list_own_attendance_days")
async def list_own_attendance_days(
    session: DbSession, member: Own, period: Annotated[Period, Depends(period_of(92))]
) -> EmployeeAttendanceDays:
    employee_id, scope = await own_scope(session, member)
    return await attendance_days(session, scope, employee_id, period)
