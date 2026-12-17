"""The signed-in person's own weeks: `/api/v1/me/timesheet-weeks` and `/me/timesheets` (D-109). No
permission is needed (PERMISSIONS §6.2)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path

from app.core.database import DbSession
from app.modules.employees.interface import own_record
from app.modules.timesheets.repositories.specs import TIMESHEET_SPEC
from app.modules.timesheets.repositories.timesheets import TimesheetRepository
from app.modules.timesheets.routers.common import CONFLICT_RESPONSES, TAGS, Now, Own
from app.modules.timesheets.schemas.sheets import OwnWeekRead, TimesheetListItem, TimesheetSave
from app.modules.timesheets.services.own_weeks import OwnWeeks
from app.modules.timesheets.services.views import TimesheetViews
from app.shared.schemas.fields import Day
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/me", tags=TAGS)
list_query = ListQueryDependency(TIMESHEET_SPEC)
WEEK = "/timesheet-weeks/{day}"

AnyDay = Annotated[Day, Path(description="Any day of the week")]


@router.get("/timesheets", name="timesheets_list_own", openapi_extra=list_query.openapi_extra)
async def list_own_timesheets(
    session: DbSession, member: Own, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[TimesheetListItem]:
    """Drafts included."""
    own = await own_record(session, member)
    page = await TimesheetRepository(session, own.organization_id).page_in(own.scope, query)
    return listed(page, await TimesheetViews(session, own.organization_id).items(page.items))


@router.get(WEEK, name="timesheets_get_own_week")
async def get_own_week(day: AnyDay, session: DbSession, member: Own, now: Now) -> OwnWeekRead:
    """The week the day is in, whether or not anything was entered for it yet."""
    week = await OwnWeeks(session, await own_record(session, member), now).read(day)
    return await TimesheetViews(session, member.organization_id).own_week(week)


@router.put(WEEK, name="timesheets_save_own_week", responses=CONFLICT_RESPONSES)
async def save_own_week(
    day: AnyDay, payload: TimesheetSave, session: DbSession, member: Own, now: Now
) -> OwnWeekRead:
    """Keeps all of the week's entries, in place of those it had, until the sheet is sent. It can
    arrive late and more than once: the same entries again change nothing, whatever the version."""
    own = await own_record(session, member)
    week = await OwnWeeks(session, own, now).save(day, payload)
    return await TimesheetViews(session, member.organization_id).own_week(week)
