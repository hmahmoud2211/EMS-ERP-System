"""Enumerations of the tenders module (D-129)."""

from enum import StrEnum
from typing import Final

from app.shared.services.state_machine import StateMachine, Transition


class TenderKind(StrEnum):
    """How the issuer asks (requirements §12)."""

    RFQ = "rfq"
    RFP = "rfp"
    PUBLIC_TENDER = "public_tender"
    PRIVATE_TENDER = "private_tender"


class TenderStatus(StrEnum):
    """Where a tender stands (BUSINESS_WORKFLOWS §9)."""

    # Being studied and prepared.
    OPEN = "open"
    SUBMITTED = "submitted"
    AWARDED = "awarded"
    LOST = "lost"
    # The organization chose not to bid.
    DECLINED = "declined"
    # The issuer called it off.
    CANCELLED = "cancelled"


class DeadlineKind(StrEnum):
    SITE_VISIT = "site_visit"
    CLARIFICATIONS = "clarifications"
    # The tender's own `submission_due_at`, kept in step by the service: one for each tender.
    SUBMISSION = "submission"
    BID_OPENING = "bid_opening"
    OTHER = "other"


TENDER: Final = StateMachine(
    Transition("submit", {TenderStatus.OPEN}, TenderStatus.SUBMITTED),
    Transition("award", {TenderStatus.SUBMITTED}, TenderStatus.AWARDED),
    Transition("lose", {TenderStatus.SUBMITTED}, TenderStatus.LOST),
    Transition("decline", {TenderStatus.OPEN}, TenderStatus.DECLINED),
    Transition("cancel", {TenderStatus.OPEN, TenderStatus.SUBMITTED}, TenderStatus.CANCELLED),
)

# Those still being prepared: their terms, deadlines, and offers change.
PREPARING: Final = frozenset({TenderStatus.OPEN})
# Those whose deadlines still matter: they are reminded of.
PENDING: Final = frozenset({TenderStatus.OPEN, TenderStatus.SUBMITTED})
# Those handed in, before or after the outcome. A cancelled one may have been too.
HANDED_IN: Final = frozenset({TenderStatus.SUBMITTED, TenderStatus.AWARDED, TenderStatus.LOST})
# Those that came to an end, on a day.
CLOSED: Final = frozenset(
    {TenderStatus.AWARDED, TenderStatus.LOST, TenderStatus.DECLINED, TenderStatus.CANCELLED}
)
