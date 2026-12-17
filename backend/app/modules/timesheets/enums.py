"""Fixed choices of the timesheets module (D-109)."""

from enum import StrEnum
from typing import Final


class TimesheetStatus(StrEnum):
    """The approval engine's, where it has one. A week has one sheet, so whatever becomes of it, its
    employee can go on with it until it is approved."""

    DRAFT = "draft"
    IN_REVIEW = "in_review"
    RETURNED = "returned"
    REJECTED = "rejected"
    APPROVED = "approved"


# What its employee may still change, and send.
EDITABLE: Final = (TimesheetStatus.DRAFT, TimesheetStatus.RETURNED, TimesheetStatus.REJECTED)
