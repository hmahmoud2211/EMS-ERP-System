"""Module error codes (API_CONVENTIONS §7), translated in `locales/<locale>.json`."""

from enum import StrEnum

from app.core.exceptions import AppError, ErrorDetail


class LeaveError(StrEnum):
    # Another policy of the type is in force on some of those days.
    POLICY_OVERLAP = "leave.policy_overlap"
    # A policy, or the leave year, that past balances were counted by.
    POLICY_IN_USE = "leave.policy_in_use"
    YEAR_IN_USE = "leave.year_in_use"

    # No policy of the type is in force for the employee on the first day.
    NO_POLICY = "leave.no_policy"
    # Nothing says which days are worked: no schedule, and no work calendar.
    NO_WORK_CALENDAR = "leave.no_work_calendar"
    # Not employed on all of those days, or suspended now.
    NOT_EMPLOYED = "leave.not_employed"
    # Every one of those days is a day off or a holiday.
    NO_DAYS = "leave.no_days"
    OVERLAP = "leave.overlap"
    TOO_SOON = "leave.too_soon"
    TOO_LATE = "leave.too_late"
    TOO_LONG = "leave.too_long"
    # The type can't be taken in the first months of service.
    WAITING_PERIOD = "leave.waiting_period"
    DOCUMENT_REQUIRED = "leave.document_required"
    INSUFFICIENT_BALANCE = "leave.insufficient_balance"
    # No request type for it, or the approvals module is off.
    APPROVAL_UNAVAILABLE = "leave.approval_unavailable"

    # Approved leave that has begun is HR's to cancel.
    ALREADY_BEGUN = "leave.already_begun"
    # HR enters, changes, and adjusts nothing of their own.
    OWN_LEAVE = "leave.own_leave"


_STATUS: dict[LeaveError, int] = dict.fromkeys(LeaveError, 409) | {LeaveError.OWN_LEAVE: 403}


def leave_error(code: LeaveError, details: list[ErrorDetail] | None = None) -> AppError:
    return AppError(code, status_code=_STATUS[code], details=details)
