"""Enumerations of the contracts module (D-130)."""

from enum import StrEnum
from typing import Final

from app.shared.services.state_machine import StateMachine, Transition


class ContractStatus(StrEnum):
    """Where a contract stands (BUSINESS_WORKFLOWS §9, A6 and A7)."""

    DRAFT = "draft"
    IN_REVIEW = "in_review"
    RETURNED = "returned"
    REJECTED = "rejected"
    APPROVED = "approved"
    # Signed by both: what it says is being done.
    ACTIVE = "active"
    COMPLETED = "completed"
    TERMINATED = "terminated"


class GuaranteeKind(StrEnum):
    ADVANCE_PAYMENT = "advance_payment"
    PERFORMANCE = "performance"
    RETENTION = "retention"
    WARRANTY = "warranty"
    OTHER = "other"


class GuaranteeStatus(StrEnum):
    ACTIVE = "active"
    # Given back to the bank: it guarantees nothing any more.
    RELEASED = "released"


class VariationStatus(StrEnum):
    """Workflow G, steps 1 to 5."""

    DRAFT = "draft"
    IN_REVIEW = "in_review"
    RETURNED = "returned"
    REJECTED = "rejected"
    # Approved internally: the customer is asked next.
    APPROVED = "approved"
    # The customer agreed: the contract was amended.
    ACCEPTED = "accepted"
    DECLINED = "declined"


# The engine's outcomes, and what the module does itself.
CONTRACT: Final = StateMachine(
    Transition("submit", {ContractStatus.DRAFT, ContractStatus.RETURNED}, ContractStatus.IN_REVIEW),
    Transition("approve", {ContractStatus.IN_REVIEW}, ContractStatus.APPROVED),
    Transition("reject", {ContractStatus.IN_REVIEW}, ContractStatus.REJECTED),
    Transition("return", {ContractStatus.IN_REVIEW}, ContractStatus.RETURNED),
    Transition(
        "withdraw", {ContractStatus.IN_REVIEW, ContractStatus.RETURNED}, ContractStatus.DRAFT
    ),
    Transition("sign", {ContractStatus.APPROVED}, ContractStatus.ACTIVE),
    Transition("complete", {ContractStatus.ACTIVE}, ContractStatus.COMPLETED),
    Transition(
        "terminate", {ContractStatus.APPROVED, ContractStatus.ACTIVE}, ContractStatus.TERMINATED
    ),
)

VARIATION: Final = StateMachine(
    Transition(
        "submit", {VariationStatus.DRAFT, VariationStatus.RETURNED}, VariationStatus.IN_REVIEW
    ),
    Transition("approve", {VariationStatus.IN_REVIEW}, VariationStatus.APPROVED),
    Transition("reject", {VariationStatus.IN_REVIEW}, VariationStatus.REJECTED),
    Transition("return", {VariationStatus.IN_REVIEW}, VariationStatus.RETURNED),
    Transition(
        "withdraw", {VariationStatus.IN_REVIEW, VariationStatus.RETURNED}, VariationStatus.DRAFT
    ),
    Transition("accept", {VariationStatus.APPROVED}, VariationStatus.ACCEPTED),
    Transition("decline", {VariationStatus.APPROVED}, VariationStatus.DECLINED),
)

# Its terms and milestones change only before it goes for approval, or once it came back.
EDITABLE: Final = frozenset({ContractStatus.DRAFT, ContractStatus.RETURNED})
# Never approved: it may be deleted, which frees its quotation or tender for another contract.
UNAPPROVED: Final = frozenset({ContractStatus.DRAFT, ContractStatus.REJECTED})
# Its guarantees still matter.
GUARANTEED: Final = frozenset(
    {
        ContractStatus.DRAFT,
        ContractStatus.IN_REVIEW,
        ContractStatus.RETURNED,
        ContractStatus.APPROVED,
        ContractStatus.ACTIVE,
        ContractStatus.COMPLETED,
    }
)
# A variation's own text and figures change.
VARIATION_EDITABLE: Final = frozenset({VariationStatus.DRAFT, VariationStatus.RETURNED})
