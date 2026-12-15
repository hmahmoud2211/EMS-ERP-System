"""The synthetic organization's working week, through the `calendar` services (D-093)."""

from sqlalchemy import select

from app.cli.seed.data import WORKING_WEEK
from app.cli.seed.seeding import Seeding
from app.modules.calendar.models import WorkCalendar
from app.modules.calendar.permissions import WORK_CALENDARS_MANAGE
from app.modules.calendar.schemas.work_calendars import WorkCalendarCreate
from app.modules.calendar.services.work_calendars import WorkCalendarService


async def seed_calendar(seeding: Seeding) -> None:
    """Only while there is no calendar at all: one that somebody made is theirs."""
    statement = (
        select(WorkCalendar.id)
        .where(WorkCalendar.organization_id == seeding.organization_id)
        .limit(1)
    )
    if (await seeding.session.execute(statement)).scalar_one_or_none() is not None:
        return
    service = WorkCalendarService(seeding.session, seeding.access(WORK_CALENDARS_MANAGE))
    await service.create(WorkCalendarCreate.model_validate(WORKING_WEEK))
    seeding.created["work calendars"] += 1
