"""The `approvals` module's tables (DATABASE_SCHEMA §9): the engine (`workflows.py`, D-089), and
request types, dynamic forms, and generic requests (`requests.py`, D-090)."""

from app.modules.approvals.models.columns import (
    CODE_PATTERN,
    COMMENT_MAX_LENGTH,
    REFERENCE_MAX_LENGTH,
    SLA_HOURS_RANGE,
    STEP_ORDER_RANGE,
)
from app.modules.approvals.models.requests import (
    DESCRIPTION_MAX_LENGTH,
    DISPLAY_ORDER_RANGE,
    GENERIC_REQUEST,
    ICON_PATTERN,
    FormDefinition,
    FormVersion,
    GenericRequest,
    RequestType,
)
from app.modules.approvals.models.workflows import (
    ApprovalDelegation,
    WorkflowAction,
    WorkflowDefinition,
    WorkflowInstance,
    WorkflowStep,
    WorkflowTask,
    WorkflowVersion,
)

__all__ = [
    "CODE_PATTERN",
    "COMMENT_MAX_LENGTH",
    "DESCRIPTION_MAX_LENGTH",
    "DISPLAY_ORDER_RANGE",
    "GENERIC_REQUEST",
    "ICON_PATTERN",
    "REFERENCE_MAX_LENGTH",
    "SLA_HOURS_RANGE",
    "STEP_ORDER_RANGE",
    "ApprovalDelegation",
    "FormDefinition",
    "FormVersion",
    "GenericRequest",
    "RequestType",
    "WorkflowAction",
    "WorkflowDefinition",
    "WorkflowInstance",
    "WorkflowStep",
    "WorkflowTask",
    "WorkflowVersion",
]
