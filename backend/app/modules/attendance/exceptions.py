"""Module error codes (API_CONVENTIONS §7), translated in `locales/<locale>.json`."""

from enum import StrEnum

from app.core.exceptions import AppError, ErrorDetail


class AttendanceError(StrEnum):
    # A shift of a schedule would begin before the one of the day before it has ended.
    SHIFTS_OVERLAP = "attendance.shifts_overlap"
    # The employee has another schedule on some of those days.
    ASSIGNMENT_OVERLAP = "attendance.assignment_overlap"
    # Given a schedule for good while another one is planned for later.
    LATER_ASSIGNMENT = "attendance.later_assignment"


_STATUS: dict[AttendanceError, int] = dict.fromkeys(AttendanceError, 409)


def attendance_error(code: AttendanceError, details: list[ErrorDetail] | None = None) -> AppError:
    return AppError(code, status_code=_STATUS[code], details=details)
