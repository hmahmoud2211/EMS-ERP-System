"""Workflow versions and their steps: `/workflow-versions` (D-089)."""

import uuid

from fastapi import APIRouter, Request

from app.core.database import DbSession
from app.modules.approvals.enums import VersionStatus
from app.modules.approvals.models import WorkflowStep, WorkflowVersion
from app.modules.approvals.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanManageWorkflows,
    CanViewWorkflows,
)
from app.modules.approvals.schemas.workflows import (
    StepRead,
    StepsReplace,
    VersionPublish,
    WorkflowVersionRead,
)
from app.modules.approvals.services.resolvers import named_approvers
from app.modules.approvals.services.versions import VersionService
from app.shared.registries import get_registry

router = APIRouter(prefix="/workflow-versions", tags=TAGS)


async def _read(
    session: DbSession, found: tuple[WorkflowVersion, list[WorkflowStep]]
) -> WorkflowVersionRead:
    version, steps = found
    named = await named_approvers(session, steps)
    return WorkflowVersionRead(
        id=version.id,
        workflow_definition_id=version.workflow_definition_id,
        version_no=version.version_no,
        status=VersionStatus(version.status),
        published_at=version.published_at,
        published_by_id=version.published_by_id,
        created_at=version.created_at,
        steps=[
            StepRead.model_validate(step).model_copy(update={"approver": named.get(step.id)})
            for step in steps
        ],
    )


@router.get("/{version_id}", name="approvals_get_workflow_version")
async def get_version(
    version_id: uuid.UUID, session: DbSession, access: CanViewWorkflows, request: Request
) -> WorkflowVersionRead:
    service = VersionService(session, access, get_registry(request.app))
    return await _read(session, await service.get(version_id))


@router.put(
    "/{version_id}/steps", name="approvals_replace_workflow_steps", responses=CONFLICT_RESPONSES
)
async def replace_steps(
    version_id: uuid.UUID,
    payload: StepsReplace,
    session: DbSession,
    access: CanManageWorkflows,
    request: Request,
) -> WorkflowVersionRead:
    """Replaces a draft's steps. Every problem with them is reported at once (`422`)."""
    service = VersionService(session, access, get_registry(request.app))
    return await _read(session, await service.replace_steps(version_id, payload))


@router.post(
    "/{version_id}/actions/publish",
    name="approvals_publish_workflow_version",
    responses=CONFLICT_RESPONSES,
)
async def publish_version(
    version_id: uuid.UUID,
    session: DbSession,
    access: CanManageWorkflows,
    request: Request,
    payload: VersionPublish | None = None,
) -> WorkflowVersionRead:
    """Freezes the draft and retires the previous published version. Requests already in review
    stay on the version they started under. One without steps is refused, unless the workflow is for
    generic requests and `without_approval` says that nobody needs to approve them."""
    service = VersionService(session, access, get_registry(request.app))
    without_approval = payload is not None and payload.without_approval
    return await _read(
        session, await service.publish(version_id, without_approval=without_approval)
    )
