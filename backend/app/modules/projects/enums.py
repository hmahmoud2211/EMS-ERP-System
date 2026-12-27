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


class ProjectTaskStatus(StrEnum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    # Something is in its way, and it says what.
    BLOCKED = "blocked"
    DONE = "done"
    CANCELLED = "cancelled"


TASK: Final = StateMachine(
    Transition("start", {ProjectTaskStatus.TODO}, ProjectTaskStatus.IN_PROGRESS),
    Transition("block", {ProjectTaskStatus.IN_PROGRESS}, ProjectTaskStatus.BLOCKED),
    Transition("unblock", {ProjectTaskStatus.BLOCKED}, ProjectTaskStatus.IN_PROGRESS),
    Transition("complete", {ProjectTaskStatus.IN_PROGRESS}, ProjectTaskStatus.DONE),
    Transition("reopen", {ProjectTaskStatus.DONE}, ProjectTaskStatus.IN_PROGRESS),
    Transition(
        "cancel",
        {ProjectTaskStatus.TODO, ProjectTaskStatus.IN_PROGRESS, ProjectTaskStatus.BLOCKED},
        ProjectTaskStatus.CANCELLED,
    ),
)
# Nothing waits for these any more.
FINISHED: Final = frozenset({ProjectTaskStatus.DONE, ProjectTaskStatus.CANCELLED})

# Still to be done: late once its planned completion has passed.
UNFINISHED: Final = frozenset({ProjectStatus.PLANNING, ProjectStatus.ACTIVE, ProjectStatus.ON_HOLD})
# Over: neither it nor its members change, and nothing more is counted by its analytic account.
OVER: Final = frozenset({ProjectStatus.CLOSED, ProjectStatus.CANCELLED})


class CostType(StrEnum):
    """What a budget is for (requirements §13)."""

    MATERIAL = "material"
    LABOR = "labor"
    TRANSPORT = "transport"
    SUBCONTRACTOR = "subcontractor"
    MISCELLANEOUS = "miscellaneous"


class ProjectBudgetStatus(StrEnum):
    """Where a revision of a budget stands (BUSINESS_WORKFLOWS §9)."""

    DRAFT = "draft"
    IN_REVIEW = "in_review"
    RETURNED = "returned"
    REJECTED = "rejected"
    # The project's budget.
    APPROVED = "approved"
    # It was, until the next one was approved.
    SUPERSEDED = "superseded"


BUDGET: Final = StateMachine(
    Transition(
        "submit",
        {ProjectBudgetStatus.DRAFT, ProjectBudgetStatus.RETURNED},
        ProjectBudgetStatus.IN_REVIEW,
    ),
    Transition("approve", {ProjectBudgetStatus.IN_REVIEW}, ProjectBudgetStatus.APPROVED),
    Transition("reject", {ProjectBudgetStatus.IN_REVIEW}, ProjectBudgetStatus.REJECTED),
    Transition("return", {ProjectBudgetStatus.IN_REVIEW}, ProjectBudgetStatus.RETURNED),
    Transition(
        "withdraw",
        {ProjectBudgetStatus.IN_REVIEW, ProjectBudgetStatus.RETURNED},
        ProjectBudgetStatus.DRAFT,
    ),
    Transition("supersede", {ProjectBudgetStatus.APPROVED}, ProjectBudgetStatus.SUPERSEDED),
)
BUDGET_EDITABLE: Final = frozenset({ProjectBudgetStatus.DRAFT, ProjectBudgetStatus.RETURNED})
# Being prepared: one at a time for each project.
BUDGET_OPEN: Final = frozenset({*BUDGET_EDITABLE, ProjectBudgetStatus.IN_REVIEW})
