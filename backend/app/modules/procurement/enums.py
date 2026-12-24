"""Enumerations of the procurement module."""

from enum import StrEnum
from typing import Final

from app.shared.services.state_machine import StateMachine, Transition


class SupplierApproval(StrEnum):
    """Whether a supplier is on the approved list."""

    # Nobody has decided yet.
    UNREVIEWED = "unreviewed"
    APPROVED = "approved"
    # It was taken off, or never put on, for the reason its note gives.
    REFUSED = "refused"


class PurchaseRequestStatus(StrEnum):
    """Where a purchase request stands (BUSINESS_WORKFLOWS §9, B1 to B3)."""

    DRAFT = "draft"
    IN_REVIEW = "in_review"
    RETURNED = "returned"
    REJECTED = "rejected"
    # To be purchased.
    APPROVED = "approved"
    # Approved, and not needed any more.
    CANCELLED = "cancelled"


class RequestOrigin(StrEnum):
    """What it is for."""

    DEPARTMENT = "department"
    WAREHOUSE = "warehouse"
    # A record of another module, such as a project.
    SOURCE = "source"


class BudgetCheck(StrEnum):
    """What the budget of the record a request is for said."""

    WITHIN_BUDGET = "within_budget"
    OVER_BUDGET = "over_budget"
    # There is no budget to ask, or the request has no total to compare.
    NOT_CHECKED = "not_checked"


# The engine's outcomes, and what the module does itself.
REQUEST: Final = StateMachine(
    Transition(
        "submit",
        {PurchaseRequestStatus.DRAFT, PurchaseRequestStatus.RETURNED},
        PurchaseRequestStatus.IN_REVIEW,
    ),
    Transition("approve", {PurchaseRequestStatus.IN_REVIEW}, PurchaseRequestStatus.APPROVED),
    Transition("reject", {PurchaseRequestStatus.IN_REVIEW}, PurchaseRequestStatus.REJECTED),
    Transition("return", {PurchaseRequestStatus.IN_REVIEW}, PurchaseRequestStatus.RETURNED),
    Transition(
        "withdraw",
        {PurchaseRequestStatus.IN_REVIEW, PurchaseRequestStatus.RETURNED},
        PurchaseRequestStatus.DRAFT,
    ),
    Transition("cancel", {PurchaseRequestStatus.APPROVED}, PurchaseRequestStatus.CANCELLED),
)
REQUEST_EDITABLE: Final = frozenset({PurchaseRequestStatus.DRAFT, PurchaseRequestStatus.RETURNED})
