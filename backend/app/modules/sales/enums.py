"""Enumerations of the sales module (D-126)."""

from enum import StrEnum
from typing import Final

from app.shared.services.state_machine import StateMachine, Transition


class RevisionStatus(StrEnum):
    """Where a revision of a quotation stands (BUSINESS_WORKFLOWS §8)."""

    DRAFT = "draft"
    IN_REVIEW = "in_review"
    RETURNED = "returned"
    APPROVED = "approved"
    REJECTED = "rejected"
    SENT = "sent"
    ACCEPTED = "accepted"
    DECLINED = "declined"
    # Sent, and not answered by the day it was valid until.
    EXPIRED = "expired"
    # Approved or sent, then followed by another revision.
    SUPERSEDED = "superseded"


REVISION: Final = StateMachine(
    Transition("submit", {RevisionStatus.DRAFT, RevisionStatus.RETURNED}, RevisionStatus.IN_REVIEW),
    Transition("approve", {RevisionStatus.IN_REVIEW}, RevisionStatus.APPROVED),
    Transition("reject", {RevisionStatus.IN_REVIEW}, RevisionStatus.REJECTED),
    Transition("return", {RevisionStatus.IN_REVIEW}, RevisionStatus.RETURNED),
    Transition(
        "withdraw", {RevisionStatus.IN_REVIEW, RevisionStatus.RETURNED}, RevisionStatus.DRAFT
    ),
    Transition("send", {RevisionStatus.APPROVED}, RevisionStatus.SENT),
    # An answer given in time may be written down after the revision expired.
    Transition("accept", {RevisionStatus.SENT, RevisionStatus.EXPIRED}, RevisionStatus.ACCEPTED),
    Transition("decline", {RevisionStatus.SENT, RevisionStatus.EXPIRED}, RevisionStatus.DECLINED),
    Transition("expire", {RevisionStatus.SENT}, RevisionStatus.EXPIRED),
    Transition(
        "supersede", {RevisionStatus.APPROVED, RevisionStatus.SENT}, RevisionStatus.SUPERSEDED
    ),
)
# Those whose terms and bill of quantities can change.
EDITABLE: Final = frozenset({RevisionStatus.DRAFT, RevisionStatus.RETURNED})
# Those that another revision may follow. One in review is decided first, and one accepted is
# changed by the contract's variations (Phase 4, P4-09).
REVISABLE: Final = frozenset(
    {
        RevisionStatus.APPROVED,
        RevisionStatus.REJECTED,
        RevisionStatus.SENT,
        RevisionStatus.DECLINED,
        RevisionStatus.EXPIRED,
    }
)
# Those that a quotation has at most one of: the revision somebody still works on.
WORKING: Final = frozenset(
    {RevisionStatus.DRAFT, RevisionStatus.IN_REVIEW, RevisionStatus.RETURNED}
)


class LineKind(StrEnum):
    """What a line of the bill of quantities costs (requirements §12)."""

    EQUIPMENT = "equipment"
    LABOR = "labor"
    INSTALLATION = "installation"
    ENGINEERING = "engineering"
    SUBCONTRACTOR = "subcontractor"
    SHIPPING_CUSTOMS = "shipping_customs"
    OTHER = "other"
