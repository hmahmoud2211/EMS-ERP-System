"""Workflow definitions: `/workflow-definitions`, and `/approval-catalog` (D-089)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, status

from app.core.database import DbSession
from app.modules.approvals.repositories.specs import WORKFLOW_SPEC
from app.modules.approvals.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanManageWorkflows,
    CanViewWorkflows,
)
from app.modules.approvals.schemas.workflows import (
    ApprovalCatalog,
    WorkflowDefinitionCreate,
    WorkflowDefinitionRead,
    WorkflowDefinitionUpdate,
    WorkflowVersionListItem,
)
from app.modules.approvals.services.versions import VersionService
from app.modules.approvals.services.workflows import WorkflowService, catalog
from app.shared.registries import get_registry
from app.shared.schemas.pagination import ListResponse
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(tags=TAGS)
list_query = ListQueryDependency(WORKFLOW_SPEC)
PREFIX = "/workflow-definitions"


@router.get("/approval-catalog", name="approvals_get_catalog")
async def get_catalog(
    session: DbSession, access: CanViewWorkflows, request: Request
) -> ApprovalCatalog:
    """The entity types a workflow may route, with their facts, the approver resolvers, and the
    roles a step may name."""
    return await catalog(session, access, get_registry(request.app))


@router.get(PREFIX, name="approvals_list_workflows", openapi_extra=list_query.openapi_extra)
async def list_workflows(
    session: DbSession,
    access: CanViewWorkflows,
    request: Request,
    query: Annotated[ListQuery, Depends(list_query)],
) -> ListResponse[WorkflowDefinitionRead]:
    page = await WorkflowService(session, access, get_registry(request.app)).page(query)
    return ListResponse[WorkflowDefinitionRead].from_page(page, WorkflowDefinitionRead)


@router.post(
    PREFIX,
    name="approvals_create_workflow",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_workflow(
    payload: WorkflowDefinitionCreate,
    session: DbSession,
    access: CanManageWorkflows,
    request: Request,
) -> WorkflowDefinitionRead:
    """Creates the workflow with an empty draft, version 1."""
    service = WorkflowService(session, access, get_registry(request.app))
    return WorkflowDefinitionRead.model_validate(await service.create(payload))


@router.get(f"{PREFIX}/{{definition_id}}", name="approvals_get_workflow")
async def get_workflow(
    definition_id: uuid.UUID, session: DbSession, access: CanViewWorkflows, request: Request
) -> WorkflowDefinitionRead:
    service = WorkflowService(session, access, get_registry(request.app))
    return WorkflowDefinitionRead.model_validate(await service.get(definition_id))


@router.patch(
    f"{PREFIX}/{{definition_id}}", name="approvals_update_workflow", responses=CONFLICT_RESPONSES
)
async def update_workflow(
    definition_id: uuid.UUID,
    payload: WorkflowDefinitionUpdate,
    session: DbSession,
    access: CanManageWorkflows,
    request: Request,
) -> WorkflowDefinitionRead:
    """Names, `active` (an inactive workflow takes no new submissions), and whether a request may
    be cancelled while in review."""
    service = WorkflowService(session, access, get_registry(request.app))
    return WorkflowDefinitionRead.model_validate(await service.update(definition_id, payload))


@router.get(f"{PREFIX}/{{definition_id}}/versions", name="approvals_list_workflow_versions")
async def list_versions(
    definition_id: uuid.UUID, session: DbSession, access: CanViewWorkflows, request: Request
) -> list[WorkflowVersionListItem]:
    """Newest first."""
    service = VersionService(session, access, get_registry(request.app))
    return [
        WorkflowVersionListItem.model_validate(v) for v in await service.versions_of(definition_id)
    ]


@router.post(
    f"{PREFIX}/{{definition_id}}/versions",
    name="approvals_create_workflow_draft",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_draft(
    definition_id: uuid.UUID, session: DbSession, access: CanManageWorkflows, request: Request
) -> WorkflowVersionListItem:
    """A new draft with the published version's steps. `409 approvals.draft_exists` if the
    workflow already has one."""
    service = VersionService(session, access, get_registry(request.app))
    return WorkflowVersionListItem.model_validate(await service.create_draft(definition_id))
