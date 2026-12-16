"""Allowlisted values of the attendance module (D-103)."""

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
