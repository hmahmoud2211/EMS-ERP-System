"""Enumerations of the projects module (D-135)."""

from enum import StrEnum
from typing import Final

from app.shared.services.state_machine import StateMachine, Transition


class ProjectStatus(StrEnum):
    """Where a project stands (BUSINESS_WORKFLOWS §9)."""

    PLANNING = "planning"
    ACTIVE = "active"
    ON_HOLD = "on_hold"
    # The work is done: what is left is paperwork, such as the handover.
    COMPLETED = "completed"
    CLOSED = "closed"
    CANCELLED = "cancelled"


class ProjectPriority(StrEnum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


PROJECT: Final = StateMachine(
    Transition("start", {ProjectStatus.PLANNING}, ProjectStatus.ACTIVE),
    Transition("hold", {ProjectStatus.ACTIVE}, ProjectStatus.ON_HOLD),
    Transition("resume", {ProjectStatus.ON_HOLD}, ProjectStatus.ACTIVE),
    Transition("complete", {ProjectStatus.ACTIVE}, ProjectStatus.COMPLETED),
    Transition("close", {ProjectStatus.COMPLETED}, ProjectStatus.CLOSED),
    Transition(
        "cancel",
        {ProjectStatus.PLANNING, ProjectStatus.ACTIVE, ProjectStatus.ON_HOLD},
        ProjectStatus.CANCELLED,
    ),
)

# Still to be done: late once its planned completion has passed.
UNFINISHED: Final = frozenset({ProjectStatus.PLANNING, ProjectStatus.ACTIVE, ProjectStatus.ON_HOLD})
# Over: neither it nor its members change, and nothing more is counted by its analytic account.
OVER: Final = frozenset({ProjectStatus.CLOSED, ProjectStatus.CANCELLED})
