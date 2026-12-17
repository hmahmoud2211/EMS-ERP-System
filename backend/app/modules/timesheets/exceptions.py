"""Module error codes (API_CONVENTIONS §7), translated in `locales/<locale>.json`."""

from enum import StrEnum

from app.core.exceptions import AppError


class TimesheetError(StrEnum):
    # Nothing was entered for the week.
    EMPTY = "timesheets.empty"
    # No request type for it, or the approvals module is off.
    APPROVAL_UNAVAILABLE = "timesheets.approval_unavailable"
    # Sheets were filled in by the week as it is.
    WEEK_IN_USE = "timesheets.week_in_use"
    # Nobody opens an approved sheet of their own again.
    OWN_SHEET = "timesheets.own_sheet"


_STATUS: dict[TimesheetError, int] = dict.fromkeys(TimesheetError, 409) | {
    TimesheetError.OWN_SHEET: 403
}


def timesheet_error(code: TimesheetError) -> AppError:
    return AppError(code, status_code=_STATUS[code])
