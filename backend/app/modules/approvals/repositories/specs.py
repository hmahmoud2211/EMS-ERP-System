"""List-endpoint specifications of the approval engine (API_CONVENTIONS §6)."""

from app.modules.approvals.enums import InstanceStatus, TaskStatus
from app.modules.approvals.models import (
    ApprovalDelegation,
    WorkflowDefinition,
    WorkflowInstance,
    WorkflowTask,
)
from app.shared.services.query import FieldType, FilterField, QuerySpec, SortField

WORKFLOW_SPEC = QuerySpec(
    tiebreaker=WorkflowDefinition.id,
    default_sort=("code",),
    filters=(
        FilterField("entity_type", WorkflowDefinition.entity_type, FieldType.STRING),
        FilterField("active", WorkflowDefinition.active, FieldType.BOOLEAN),
    ),
    sorts=(
        SortField("code", WorkflowDefinition.code, FieldType.STRING),
        SortField("created_at", WorkflowDefinition.created_at, FieldType.DATETIME),
    ),
    search_columns=(
        WorkflowDefinition.code,
        WorkflowDefinition.name_en,
        WorkflowDefinition.name_ar,
    ),
)

# The inbox and the unassigned queue: oldest first, so nothing waits behind newer work.
TASK_SPEC = QuerySpec(
    tiebreaker=WorkflowTask.id,
    default_sort=("created_at",),
    filters=(
        FilterField("status", WorkflowTask.status, FieldType.CHOICE, choices=tuple(TaskStatus)),
        FilterField("due_at", WorkflowTask.due_at, FieldType.DATETIME, nullable=True),
    ),
    sorts=(
        SortField("created_at", WorkflowTask.created_at, FieldType.DATETIME),
        SortField("due_at", WorkflowTask.due_at, FieldType.DATETIME, nullable=True),
    ),
)

INSTANCE_SPEC = QuerySpec(
    tiebreaker=WorkflowInstance.id,
    default_sort=("-submitted_at",),
    filters=(
        FilterField(
            "status", WorkflowInstance.status, FieldType.CHOICE, choices=tuple(InstanceStatus)
        ),
        FilterField("entity_type", WorkflowInstance.entity_type, FieldType.STRING),
        FilterField("entity_id", WorkflowInstance.entity_id, FieldType.UUID),
        FilterField("requester_user_id", WorkflowInstance.requester_user_id, FieldType.UUID),
        FilterField("submitted_at", WorkflowInstance.submitted_at, FieldType.DATETIME),
    ),
    sorts=(SortField("submitted_at", WorkflowInstance.submitted_at, FieldType.DATETIME),),
    search_columns=(WorkflowInstance.reference,),
)

DELEGATION_SPEC = QuerySpec(
    tiebreaker=ApprovalDelegation.id,
    default_sort=("-starts_at",),
    filters=(
        FilterField("delegator_user_id", ApprovalDelegation.delegator_user_id, FieldType.UUID),
        FilterField("delegate_user_id", ApprovalDelegation.delegate_user_id, FieldType.UUID),
        FilterField("revoked_at", ApprovalDelegation.revoked_at, FieldType.DATETIME, nullable=True),
        FilterField("ends_at", ApprovalDelegation.ends_at, FieldType.DATETIME),
    ),
    sorts=(SortField("starts_at", ApprovalDelegation.starts_at, FieldType.DATETIME),),
)
