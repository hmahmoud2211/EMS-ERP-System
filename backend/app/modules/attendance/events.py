"""Events of the `attendance` module (ARCHITECTURE §6.4)."""

import uuid
from datetime import date
from typing import Any, Final

from pydantic import BaseModel

from app.shared.services.outbox import EventType


class DayLeftOpen(BaseModel):
    employee_id: uuid.UUID
    work_date: date


# A day was closed on somebody who hadn't checked out.
DAY_LEFT_OPEN: Final = EventType("attendance.record.left_open", DayLeftOpen)

EVENT_TYPES: Final[tuple[EventType[Any], ...]] = (DAY_LEFT_OPEN,)
