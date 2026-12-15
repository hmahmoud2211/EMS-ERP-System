"""When an event is (D-093): its dates if it lasts all day, else its instants."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from typing import Any, Final
from zoneinfo import ZoneInfo

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode

MAX_LENGTH: Final = timedelta(days=366)
DATES: Final = ("starts_on", "ends_on")
INSTANTS: Final = ("starts_at", "ends_at")
TIME_FIELDS: Final = frozenset({"all_day", *DATES, *INSTANTS})


@dataclass(frozen=True, slots=True)
class EventTimes:
    starts_at: datetime
    ends_at: datetime
    starts_on: date | None = None
    ends_on: date | None = None

    def values(self) -> dict[str, Any]:
        return {name: getattr(self, name) for name in (*INSTANTS, *DATES)}


def event_times(values: Mapping[str, Any], timezone: str) -> EventTimes:
    """From a request's `all_day` and either its dates or its instants; `422` for the fields that
    are missing, out of order, or of the other kind."""
    all_day = bool(values.get("all_day"))
    needed, other = (DATES, INSTANTS) if all_day else (INSTANTS, DATES)
    details = [
        field_detail(name, FieldErrorCode.REQUIRED) for name in needed if values.get(name) is None
    ]
    details += [
        field_detail(name, FieldErrorCode.UNKNOWN_FIELD, message_key="errors.calendar.time_kind")
        for name in other
        if values.get(name) is not None
    ]
    if details:
        raise AppError(ErrorCode.VALIDATION_ERROR, details=details)
    start, end = values[needed[0]], values[needed[1]]
    if not start <= end <= start + MAX_LENGTH:
        bounds = {"min": start.isoformat(), "max": (start + MAX_LENGTH).isoformat()}
        detail = field_detail(needed[1], FieldErrorCode.OUT_OF_RANGE, bounds)
        raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])
    if not all_day:
        return EventTimes(start.astimezone(UTC), end.astimezone(UTC))
    zone = ZoneInfo(timezone)
    return EventTimes(_midnight(start, zone), _midnight(end + timedelta(days=1), zone), start, end)


def _midnight(day: date, zone: ZoneInfo) -> datetime:
    return datetime.combine(day, time.min, tzinfo=zone).astimezone(UTC)
