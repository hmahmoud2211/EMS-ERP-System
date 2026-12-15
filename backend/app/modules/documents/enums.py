"""Allowlisted values of the documents module, and a document's state machine (D-092)."""

from enum import StrEnum
from typing import Final

from app.shared.services.state_machine import StateMachine, Transition


class Confidentiality(StrEnum):
    """Least confidential first. Reading a level needs its own permission, except `internal`."""

    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    RESTRICTED = "restricted"

    @property
    def rank(self) -> int:
        return tuple(Confidentiality).index(self)


class DocumentStatus(StrEnum):
    """`in_review` and `returned` cover an approval in progress."""

    DRAFT = "draft"
    IN_REVIEW = "in_review"
    RETURNED = "returned"
    APPROVED = "approved"
    REJECTED = "rejected"
    ARCHIVED = "archived"


# The approval engine's outcomes decide a review; everything else is the editors'.
DOCUMENT: Final = StateMachine(
    Transition("submit", {DocumentStatus.DRAFT, DocumentStatus.RETURNED}, DocumentStatus.IN_REVIEW),
    Transition("approve", {DocumentStatus.IN_REVIEW}, DocumentStatus.APPROVED),
    Transition("reject", {DocumentStatus.IN_REVIEW}, DocumentStatus.REJECTED),
    Transition("return", {DocumentStatus.IN_REVIEW}, DocumentStatus.RETURNED),
    Transition(
        "withdraw", {DocumentStatus.IN_REVIEW, DocumentStatus.RETURNED}, DocumentStatus.DRAFT
    ),
    # A new version of a decided document needs a decision of its own.
    Transition("revise", {DocumentStatus.APPROVED, DocumentStatus.REJECTED}, DocumentStatus.DRAFT),
    Transition(
        "archive",
        {DocumentStatus.DRAFT, DocumentStatus.APPROVED, DocumentStatus.REJECTED},
        DocumentStatus.ARCHIVED,
    ),
    Transition("restore", {DocumentStatus.ARCHIVED}, DocumentStatus.DRAFT),
    # When its current version had been approved.
    Transition("restore_approved", {DocumentStatus.ARCHIVED}, DocumentStatus.APPROVED),
)
IN_APPROVAL: Final = (DocumentStatus.IN_REVIEW, DocumentStatus.RETURNED)
LOCKED: Final = (DocumentStatus.IN_REVIEW, DocumentStatus.ARCHIVED)


class RetentionAction(StrEnum):
    """What happens once a document's retention period ends."""

    # Its owner is asked to decide.
    REVIEW = "review"
    ARCHIVE = "archive"
    # Archived, and deleted for good 30 days later.
    DELETE = "delete"
