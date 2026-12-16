"""Allowlisted values of the attendance module (D-103, D-104)."""

from enum import StrEnum


class WorkMode(StrEnum):
    """Where a day is worked."""

    OFFICE = "office"
    REMOTE = "remote"
    # Outside the organization's own offices, such as at a client's plant.
    SITE = "site"


class PlanSource(StrEnum):
    """What says whether, and when, an employee works on a day."""

    # The work calendar of their branch: they have no schedule of their own.
    CALENDAR = "calendar"
    SCHEDULE = "schedule"
    # A shift, or a day off, given to them for that day in place of what they would have.
    SHIFT = "shift"


class DayPart(StrEnum):
    """How much of a day somebody is excused from. The halves meet at midday, whatever the hours."""

    FULL = "full"
    MORNING = "morning"
    AFTERNOON = "afternoon"


class AttendanceStatus(StrEnum):
    """What a recorded day came to."""

    # Somebody is checked in, and their day isn't closed yet.
    OPEN = "open"
    # They came, and checked out each time.
    PRESENT = "present"
    # They came, and never checked out. A correction completes it.
    INCOMPLETE = "incomplete"
    # They were to work, and weren't there during any of it.
    ABSENT = "absent"
    # Excused from the whole day, and they didn't come.
    ON_LEAVE = "on_leave"
    # Nothing to work, and nothing worked: what they had was corrected away, or the plan changed.
    OFF = "off"


class CheckMethod(StrEnum):
    """Who says when somebody came or left. Devices at a door come later (Q-019)."""

    # They did, in the app.
    MOBILE = "mobile"
    # A correction that was approved, or that HR entered.
    MANUAL = "manual"


class PlaceResult(StrEnum):
    """Where somebody checked in or out, compared with the business locations (D-104). The position
    itself is never kept."""

    INSIDE = "inside"
    OUTSIDE = "outside"
    # The device didn't say, or not exactly enough, or no location has coordinates.
    UNKNOWN = "unknown"


class LocationUse(StrEnum):
    """What the app asks of the device at a check-in."""

    # Nothing: the location check is off.
    OFF = "off"
    # Where it is. Without an answer, the check-in counts all the same.
    ASKED = "asked"
    # Nobody checks in outside the business locations that day.
    REQUIRED = "required"


class CorrectionOrigin(StrEnum):
    # The employee asked for it, and it goes through the approval engine.
    REQUEST = "request"
    # HR entered it.
    ENTRY = "entry"
