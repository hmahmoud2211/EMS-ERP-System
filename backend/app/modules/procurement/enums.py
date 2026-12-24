"""Enumerations of the procurement module."""

from enum import StrEnum


class SupplierApproval(StrEnum):
    """Whether a supplier is on the approved list."""

    # Nobody has decided yet.
    UNREVIEWED = "unreviewed"
    APPROVED = "approved"
    # It was taken off, or never put on, for the reason its note gives.
    REFUSED = "refused"
