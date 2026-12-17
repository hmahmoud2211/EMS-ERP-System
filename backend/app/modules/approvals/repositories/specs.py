"""List-endpoint specifications of the approval engine (API_CONVENTIONS §6)."""

from app.modules.approvals.enums import InstanceStatus, RequestStatus, TaskStatus
from app.modules.approvals.models import (
    ApprovalDelegation,
    FormDefinition,
    GenericRequest,
    RequestType,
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
        FilterField(
            "request_type_id", ApprovalDelegation.request_type_id, FieldType.UUID, nullable=True
        ),
    ),
    sorts=(SortField("starts_at", ApprovalDelegation.starts_at, FieldType.DATETIME),),
)

FORM_SPEC = QuerySpec(
    tiebreaker=FormDefinition.id,
    default_sort=("code",),
    filters=(FilterField("active", FormDefinition.active, FieldType.BOOLEAN),),
    sorts=(
        SortField("code", FormDefinition.code, FieldType.STRING),
        SortField("created_at", FormDefinition.created_at, FieldType.DATETIME),
    ),
    search_columns=(FormDefinition.code, FormDefinition.name_en, FormDefinition.name_ar),
)

REQUEST_TYPE_SPEC = QuerySpec(
    tiebreaker=RequestType.id,
    default_sort=("display_order",),
    filters=(
        FilterField("active", RequestType.active, FieldType.BOOLEAN),
        FilterField("entity_type", RequestType.entity_type, FieldType.STRING),
        FilterField("workflow_definition_id", RequestType.workflow_definition_id, FieldType.UUID),
        FilterField(
            "form_definition_id", RequestType.form_definition_id, FieldType.UUID, nullable=True
        ),
        FilterField("department_id", RequestType.department_id, FieldType.UUID, nullable=True),
    ),
    sorts=(
        SortField("display_order", RequestType.display_order, FieldType.INTEGER),
        SortField("code", RequestType.code, FieldType.STRING),
    ),
    search_columns=(RequestType.code, RequestType.name_en, RequestType.name_ar),
)

# A requester's own requests, newest first.
GENERIC_REQUEST_SPEC = QuerySpec(
    tiebreaker=GenericRequest.id,
    default_sort=("-created_at",),
    filters=(
        FilterField(
            "status", GenericRequest.status, FieldType.CHOICE, choices=tuple(RequestStatus)
        ),
        FilterField("request_type_id", GenericRequest.request_type_id, FieldType.UUID),
        FilterField("submitted_at", GenericRequest.submitted_at, FieldType.DATETIME, nullable=True),
    ),
    sorts=(
        SortField("created_at", GenericRequest.created_at, FieldType.DATETIME),
        SortField("submitted_at", GenericRequest.submitted_at, FieldType.DATETIME, nullable=True),
    ),
    search_columns=(GenericRequest.number,),
)
