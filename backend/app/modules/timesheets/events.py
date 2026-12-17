"""Events the timesheets module records in the outbox (D-087, D-109)."""

import uuid
from typing import Final

from pydantic import BaseModel

from app.shared.services.outbox import EventType


class TimesheetReopened(BaseModel):
    timesheet_id: uuid.UUID


TIMESHEET_REOPENED: Final = EventType("timesheets.timesheet.reopened", TimesheetReopened)

EVENT_TYPES: Final = (TIMESHEET_REOPENED,)
