"""Module error codes (API_CONVENTIONS §7), translated in `locales/<locale>.json`."""

from enum import StrEnum

from app.core.exceptions import AppError


class CalendarError(StrEnum):
    # An organization's default calendar can't be deleted: make another one the default first.
    DEFAULT_CALENDAR = "calendar.default_calendar"
    # It has ended, so it can't be answered or cancelled.
    EVENT_OVER = "calendar.event_over"


_STATUS: dict[CalendarError, int] = dict.fromkeys(CalendarError, 409)


def calendar_error(code: CalendarError) -> AppError:
    return AppError(code, status_code=_STATUS[code])
