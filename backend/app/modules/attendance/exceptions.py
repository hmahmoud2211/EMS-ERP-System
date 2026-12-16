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

    # Not employed on that day, or suspended now.
    NOT_EMPLOYED = "attendance.not_employed"
    ALREADY_CHECKED_IN = "attendance.already_checked_in"
    NOT_CHECKED_IN = "attendance.not_checked_in"
    # Before the last check-in or check-out, which the server already has.
    OUT_OF_ORDER = "attendance.out_of_order"
    # It waited on the phone for longer than the organization allows.
    TOO_OLD = "attendance.too_old"
    CHECK_OUT_TOO_LATE = "attendance.check_out_too_late"
    # The organization lets nobody check in outside its locations.
    OUTSIDE_LOCATION = "attendance.outside_location"
    LOCATION_REQUIRED = "attendance.location_required"
    REMOTE_NOT_PLANNED = "attendance.remote_not_planned"

    # Somebody may still check in or out on the day.
    DAY_STILL_OPEN = "attendance.day_still_open"
    REQUEST_OPEN = "attendance.request_open"
    # The times asked for meet those of another day.
    STAYS_OVERLAP = "attendance.stays_overlap"
    # No request type for it, or the approvals module is off.
    APPROVAL_UNAVAILABLE = "attendance.approval_unavailable"
    # HR enters no attendance of their own.
    OWN_ATTENDANCE = "attendance.own_attendance"


_STATUS: dict[AttendanceError, int] = dict.fromkeys(AttendanceError, 409) | {
    AttendanceError.OWN_ATTENDANCE: 403
}


def attendance_error(code: AttendanceError, details: list[ErrorDetail] | None = None) -> AppError:
    return AppError(code, status_code=_STATUS[code], details=details)
