"""Synthetic approvals (D-089): a direct manager decides on what their people ask for in Phase 3's
modules, and on their quotations (D-126), contracts, variations (D-130), purchase requests (D-167),
and purchase orders (D-169). Nobody can ask for any of it without a request type."""

import uuid
from functools import partial
from typing import Final

from app.cli.seed.seeding import Seeding
from app.modules.approvals.models import RequestType, WorkflowDefinition
from app.modules.approvals.permissions import REQUEST_TYPES_MANAGE, WORKFLOWS_MANAGE
from app.modules.approvals.schemas.request_types import RequestTypeCreate
from app.modules.approvals.schemas.workflows import (
    StepsReplace,
    StepWrite,
    WorkflowDefinitionCreate,
)
from app.modules.approvals.services.request_types import RequestTypeService
from app.modules.approvals.services.versions import VersionService
from app.modules.approvals.services.workflows import WorkflowService
from app.modules.attendance.models import CORRECTION, OVERTIME
from app.modules.contracts.models import CONTRACT, VARIATION
from app.modules.leave.models import LEAVE_REQUEST
from app.modules.procurement.models import PURCHASE_ORDER, PURCHASE_REQUEST
from app.modules.sales.models import QUOTATION
from app.modules.timesheets.models import TIMESHEET

# (code of the workflow and of the request type, what it is for, English name, Arabic name, icon)
APPROVED_BY_THE_MANAGER: Final = (
    (
        "synthetic_attendance_correction",
        CORRECTION,
        "Synthetic attendance correction",
        "تصحيح حضور تجريبي",
        "clock-edit-outline",
    ),
    (
        "synthetic_overtime",
        OVERTIME,
        "Synthetic overtime",
        "عمل إضافي تجريبي",
        "clock-plus-outline",
    ),
    ("synthetic_leave", LEAVE_REQUEST, "Synthetic leave", "إجازة تجريبية", "beach"),
    (
        "synthetic_timesheet",
        TIMESHEET,
        "Synthetic timesheet",
        "كشف ساعات تجريبي",
        "timetable",
    ),
    (
        "synthetic_quotation",
        QUOTATION,
        "Synthetic quotation",
        "عرض سعر تجريبي",
        "file-document-outline",
    ),
    ("synthetic_contract", CONTRACT, "Synthetic contract", "عقد تجريبي", "file-sign"),
    (
        "synthetic_variation",
        VARIATION,
        "Synthetic variation order",
        "أمر تغييري تجريبي",
        "file-replace-outline",
    ),
    (
        "synthetic_purchase_request",
        PURCHASE_REQUEST,
        "Synthetic purchase request",
        "طلب شراء تجريبي",
        "cart-outline",
    ),
    (
        "synthetic_purchase_order",
        PURCHASE_ORDER,
        "Synthetic purchase order",
        "أمر شراء تجريبي",
        "clipboard-list-outline",
    ),
)


async def seed_approvals(seeding: Seeding) -> None:
    registry = seeding.runtime.registry
    types = RequestTypeService(seeding.session, seeding.access(REQUEST_TYPES_MANAGE), registry)
    for code, entity_type, name_en, name_ar, icon in APPROVED_BY_THE_MANAGER:
        workflow = WorkflowDefinitionCreate(
            code=code,
            name_en=name_en,
            name_ar=name_ar,
            entity_type=entity_type,
            cancellable_in_review=True,
        )
        workflow_id = await seeding.ensure(
            "approval workflows",
            code,
            WorkflowDefinition,
            partial(publish_workflow, seeding, workflow),
        )
        request_type = RequestTypeCreate(
            code=code,
            name_en=name_en,
            name_ar=name_ar,
            entity_type=entity_type,
            workflow_definition_id=workflow_id,
            icon=icon,
        )
        await seeding.ensure(
            "request types", code, RequestType, partial(types.create, request_type)
        )


async def publish_workflow(
    seeding: Seeding, payload: WorkflowDefinitionCreate, *, without_approval: bool = False
) -> WorkflowDefinition:
    """With one step, the direct manager, or with none."""
    session, registry = seeding.session, seeding.runtime.registry
    access = seeding.access(WORKFLOWS_MANAGE)
    workflow = await WorkflowService(session, access, registry).create(payload)
    workflow_id: uuid.UUID = workflow.id
    versions = VersionService(session, access, registry)
    [draft] = await versions.versions_of(workflow_id)
    if without_approval:
        await versions.publish(draft.id, without_approval=True)
        return workflow
    step = StepWrite(
        step_order=1,
        name_en="Direct manager",
        name_ar="المدير المباشر",
        resolver_type="direct_manager",
    )
    await versions.replace_steps(draft.id, StepsReplace(steps=[step]))
    await versions.publish(draft.id)
    return workflow
