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


class RfqStatus(StrEnum):
    """Where a request for quotation stands (BUSINESS_WORKFLOWS §9, B4 and B5)."""

    DRAFT = "draft"
    # The suppliers have it, and their quotations are written down.
    SENT = "sent"
    # One of the quotations was selected.
    CLOSED = "closed"
    # It was sent, and nothing came of it.
    CANCELLED = "cancelled"


class SupplierResponse(StrEnum):
    """What a supplier that was asked said."""

    WAITING = "waiting"
    QUOTED = "quoted"
    DECLINED = "declined"


class PurchaseOrderStatus(StrEnum):
    """Where a purchase order stands (BUSINESS_WORKFLOWS §9, B6 and B7)."""

    DRAFT = "draft"
    IN_REVIEW = "in_review"
    RETURNED = "returned"
    REJECTED = "rejected"
    APPROVED = "approved"
    # The supplier has it.
    SENT = "sent"
    PARTIALLY_RECEIVED = "partially_received"
    RECEIVED = "received"
    # Nothing more is expected, though not all of it came.
    CLOSED = "closed"
    CANCELLED = "cancelled"


class PriceBasis(StrEnum):
    """What an order's prices rest on."""

    # No price, nor the delivery, is above the selected quotation's.
    QUOTED = "quoted"
    ABOVE_QUOTATION = "above_quotation"
    # No quotation was selected for it.
    UNQUOTED = "unquoted"


class ReturnReason(StrEnum):
    """Why goods go back to their supplier."""

    # An inspection rejected them. Only an inspection gives it.
    REJECTED = "rejected"
    DAMAGED = "damaged"
    WRONG_ITEM = "wrong_item"
    NOT_NEEDED = "not_needed"
    # The receipt was written down wrongly.
    CORRECTION = "correction"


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

# Another quotation of a closed one may be selected in place of the first (`services/selection`).
RFQ_MACHINE: Final = StateMachine(
    Transition("send", {RfqStatus.DRAFT}, RfqStatus.SENT),
    Transition("select", {RfqStatus.SENT}, RfqStatus.CLOSED),
    Transition("cancel", {RfqStatus.SENT}, RfqStatus.CANCELLED),
)

# `revise` opens an order again, to be approved anew. A draft that was never decided on is deleted,
# and not cancelled (`services/orders`).
ORDER: Final = StateMachine(
    Transition(
        "submit",
        {PurchaseOrderStatus.DRAFT, PurchaseOrderStatus.RETURNED},
        PurchaseOrderStatus.IN_REVIEW,
    ),
    Transition("approve", {PurchaseOrderStatus.IN_REVIEW}, PurchaseOrderStatus.APPROVED),
    Transition("reject", {PurchaseOrderStatus.IN_REVIEW}, PurchaseOrderStatus.REJECTED),
    Transition("return", {PurchaseOrderStatus.IN_REVIEW}, PurchaseOrderStatus.RETURNED),
    Transition(
        "withdraw",
        {PurchaseOrderStatus.IN_REVIEW, PurchaseOrderStatus.RETURNED},
        PurchaseOrderStatus.DRAFT,
    ),
    Transition("send", {PurchaseOrderStatus.APPROVED}, PurchaseOrderStatus.SENT),
    # Receipts and returns move it between the two (`services/received`).
    Transition("close", {PurchaseOrderStatus.PARTIALLY_RECEIVED}, PurchaseOrderStatus.CLOSED),
    Transition(
        "revise",
        {PurchaseOrderStatus.APPROVED, PurchaseOrderStatus.SENT, PurchaseOrderStatus.REJECTED},
        PurchaseOrderStatus.DRAFT,
    ),
    Transition(
        "cancel",
        {
            PurchaseOrderStatus.DRAFT,
            PurchaseOrderStatus.REJECTED,
            PurchaseOrderStatus.APPROVED,
            PurchaseOrderStatus.SENT,
        },
        PurchaseOrderStatus.CANCELLED,
    ),
)
ORDER_EDITABLE: Final = frozenset({PurchaseOrderStatus.DRAFT, PurchaseOrderStatus.RETURNED})
# They order nothing.
ORDER_DEAD: Final = frozenset({PurchaseOrderStatus.REJECTED, PurchaseOrderStatus.CANCELLED})
# The supplier has it, and more may come.
ORDER_OPEN: Final = frozenset({PurchaseOrderStatus.SENT, PurchaseOrderStatus.PARTIALLY_RECEIVED})
# Approved as it is. Its contact, its day, and how it is shipped still change.
ORDER_APPROVED: Final = frozenset({PurchaseOrderStatus.APPROVED, *ORDER_OPEN})
# What it orders was approved, and isn't being changed.
ORDER_SETTLED: Final = frozenset(
    {*ORDER_APPROVED, PurchaseOrderStatus.RECEIVED, PurchaseOrderStatus.CLOSED}
)
