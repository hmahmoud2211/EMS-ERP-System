"""Allowlisted values of the approval engine (DATABASE_SCHEMA §9), and its state machine."""

from enum import StrEnum

from app.shared.services.state_machine import StateMachine, Transition


class VersionStatus(StrEnum):
    """A draft is edited; publishing freezes it and retires the previous published version."""

    DRAFT = "draft"
    PUBLISHED = "published"
    RETIRED = "retired"


class ParallelMode(StrEnum):
    """How a stage of parallel steps completes: every step approved, or the first one."""

    ALL = "all"
    ANY = "any"


class EscalationAction(StrEnum):
    NONE = "none"
    NOTIFY = "notify"
    REASSIGN_TO_MANAGER = "reassign_to_manager"


class InstanceStatus(StrEnum):
    """`submitted` is the record's own status: an instance starts in review, or approved at once
    when no step applies."""

    IN_REVIEW = "in_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    RETURNED = "returned"
    CANCELLED = "cancelled"


OPEN_STATUSES = (InstanceStatus.IN_REVIEW, InstanceStatus.RETURNED)

INSTANCE = StateMachine(
    Transition("approve", {InstanceStatus.IN_REVIEW}, InstanceStatus.APPROVED),
    Transition("reject", {InstanceStatus.IN_REVIEW}, InstanceStatus.REJECTED),
    Transition("return", {InstanceStatus.IN_REVIEW}, InstanceStatus.RETURNED),
    Transition("resubmit", {InstanceStatus.RETURNED}, InstanceStatus.IN_REVIEW),
    Transition("cancel", OPEN_STATUSES, InstanceStatus.CANCELLED),
)


class TaskStatus(StrEnum):
    """`skipped`: another approver settled the step or the stage. `cancelled`: the instance was
    decided, returned, or cancelled first."""

    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    RETURNED = "returned"
    SKIPPED = "skipped"
    CANCELLED = "cancelled"


class ActionType(StrEnum):
    """`return` also covers "request changes": both send the record back to its requester."""

    SUBMIT = "submit"
    RESUBMIT = "resubmit"
    APPROVE = "approve"
    REJECT = "reject"
    RETURN = "return"
    CANCEL = "cancel"
    DELEGATE = "delegate"
    REASSIGN = "reassign"
    ESCALATE = "escalate"
    COMMENT = "comment"


TASK = StateMachine(
    Transition("approve", {TaskStatus.PENDING}, TaskStatus.APPROVED),
    Transition("reject", {TaskStatus.PENDING}, TaskStatus.REJECTED),
    Transition("return", {TaskStatus.PENDING}, TaskStatus.RETURNED),
    Transition("skip", {TaskStatus.PENDING}, TaskStatus.SKIPPED),
    Transition("cancel", {TaskStatus.PENDING}, TaskStatus.CANCELLED),
)


class RequestStatus(StrEnum):
    """A generic request's own status (D-090). `in_review` covers its approval, from submission."""

    DRAFT = "draft"
    IN_REVIEW = "in_review"
    RETURNED = "returned"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELLED = "cancelled"


# The engine's outcomes move a generic request; its requester only creates, edits, and submits it.
REQUEST = StateMachine(
    Transition("submit", {RequestStatus.DRAFT, RequestStatus.RETURNED}, RequestStatus.IN_REVIEW),
    Transition("approve", {RequestStatus.IN_REVIEW}, RequestStatus.APPROVED),
    Transition("reject", {RequestStatus.IN_REVIEW}, RequestStatus.REJECTED),
    Transition("return", {RequestStatus.IN_REVIEW}, RequestStatus.RETURNED),
    Transition(
        "cancel", {RequestStatus.IN_REVIEW, RequestStatus.RETURNED}, RequestStatus.CANCELLED
    ),
)
EDITABLE_STATUSES = (RequestStatus.DRAFT, RequestStatus.RETURNED)


class FieldType(StrEnum):
    """The dynamic-form field types the app renders (Rule §14, D-090). Unknown types are refused
    when a form is saved, and ignored by the app."""

    TEXT = "text"
    EMAIL = "email"
    PHONE = "phone"
    NUMBER = "number"
    CURRENCY = "currency"
    DATE = "date"
    TIME = "time"
    DATE_RANGE = "date_range"
    SELECT = "select"
    MULTI_SELECT = "multi_select"
    RADIO = "radio"
    CHECKBOX = "checkbox"
    SWITCH = "switch"
    EMPLOYEE = "employee"
    DEPARTMENT = "department"
    FILE = "file"
