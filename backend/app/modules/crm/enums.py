"""Enumerations of the CRM module."""

from enum import StrEnum
from typing import Final

from app.shared.services.state_machine import StateMachine, Transition


class CustomerKind(StrEnum):
    COMPANY = "company"
    INDIVIDUAL = "individual"


class StageOutcome(StrEnum):
    """What a stage of the pipeline means, whatever the organization calls it (D-034)."""

    OPEN = "open"
    WON = "won"
    LOST = "lost"


class LeadStatus(StrEnum):
    NEW = "new"
    CONTACTED = "contacted"
    # It became a customer with an opportunity.
    QUALIFIED = "qualified"
    DISQUALIFIED = "disqualified"


LEAD_LIFECYCLE: Final = StateMachine(
    Transition("contact", {LeadStatus.NEW}, LeadStatus.CONTACTED),
    Transition("qualify", {LeadStatus.NEW, LeadStatus.CONTACTED}, LeadStatus.QUALIFIED),
    Transition("disqualify", {LeadStatus.NEW, LeadStatus.CONTACTED}, LeadStatus.DISQUALIFIED),
    Transition("reopen", {LeadStatus.DISQUALIFIED}, LeadStatus.NEW),
)
# Those in which somebody still works on it.
OPEN_LEADS: Final = frozenset({LeadStatus.NEW, LeadStatus.CONTACTED})


class ActivityKind(StrEnum):
    CALL = "call"
    MEETING = "meeting"
    VISIT = "visit"
    EMAIL = "email"
    FOLLOW_UP = "follow_up"
    NOTE = "note"


class ActivityStatus(StrEnum):
    PLANNED = "planned"
    DONE = "done"
