"""Allowlisted values of the leave module (D-107)."""

from enum import StrEnum


class DayCount(StrEnum):
    """Which days of a leave are taken off the balance."""

    # Those the employee would have worked, by their own schedule or work calendar.
    WORKING_DAYS = "working_days"
    # Every one, days off and holidays too.
    CALENDAR_DAYS = "calendar_days"


class LeaveAccrual(StrEnum):
    """When the days of a leave year are given."""

    # All of them as it begins, or as the employee joins.
    YEARLY = "yearly"
    # A twelfth as each month ends.
    MONTHLY = "monthly"


class LeaveEntryKind(StrEnum):
    """Why a balance changed."""

    ACCRUAL = "accrual"
    # Leave that was approved, or, with the other sign, given back.
    USAGE = "usage"
    # Not carried into the next leave year, or not used in time once it was.
    EXPIRY = "expiry"
    # Entered by HR, with a reason.
    ADJUSTMENT = "adjustment"


class LeaveOrigin(StrEnum):
    # The employee asked for it, and it goes through the approval engine.
    REQUEST = "request"
    # HR entered it.
    ENTRY = "entry"
