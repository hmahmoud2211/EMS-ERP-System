"""Allowlisted values of the calendar module (D-093)."""

from enum import StrEnum


class CalendarEventType(StrEnum):
    """What an event is, for its label and colour. `visibility` says who sees it."""

    COMPANY = "company"
    DEPARTMENT = "department"
    MEETING = "meeting"
    DEADLINE = "deadline"


class EventVisibility(StrEnum):
    """Who sees an event, besides its organizer and the people invited to it."""

    ORGANIZATION = "organization"
    # Everyone in the event's department and the departments under it.
    DEPARTMENT = "department"
    INVITEES = "invitees"


class EventStatus(StrEnum):
    SCHEDULED = "scheduled"
    # Final. A cancelled event stays in the calendar, marked as such.
    CANCELLED = "cancelled"


class AttendeeResponse(StrEnum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    DECLINED = "declined"


class DayKind(StrEnum):
    """What a date is in a work calendar."""

    WORKING = "working"
    # A holiday of half a day: worked for the other half.
    HALF_HOLIDAY = "half_holiday"
    HOLIDAY = "holiday"
    # Outside the working week, such as a Friday, also when a holiday falls on it.
    DAY_OFF = "day_off"
