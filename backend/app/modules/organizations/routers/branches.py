"""Branches of the active organization: `/api/v1/branches`."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.modules.organizations.repositories.specs import BRANCH_SPEC
from app.modules.organizations.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanManageBranches,
    CanView,
)
from app.modules.organizations.schemas.branches import (
    BranchCreate,
    BranchListItem,
    BranchRead,
    BranchUpdate,
)
from app.modules.organizations.services.branches import BranchService
from app.shared.http import set_location
from app.shared.schemas.base import ActionRequest
from app.shared.schemas.pagination import ListResponse
from app.shared.services.query import ListQuery, ListQueryDependency
from app.shared.services.usage import ActiveUsage

router = APIRouter(prefix="/branches", tags=TAGS)
list_query = ListQueryDependency(BRANCH_SPEC)


@router.get("", name="organizations_list_branches", openapi_extra=list_query.openapi_extra)
async def list_branches(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[BranchListItem]:
    page = await BranchService(session, access).page(query)
    return ListResponse[BranchListItem].from_page(page, BranchListItem)


@router.get("/{branch_id}", name="organizations_get_branch")
async def get_branch(branch_id: uuid.UUID, session: DbSession, access: CanView) -> BranchRead:
    return BranchRead.model_validate(await BranchService(session, access).get(branch_id))


@router.post(
    "",
    name="organizations_create_branch",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_branch(
    payload: BranchCreate,
    session: DbSession,
    access: CanManageBranches,
    request: Request,
    response: Response,
) -> BranchRead:
    branch = await BranchService(session, access).create(payload)
    set_location(request, response, "organizations_get_branch", branch_id=branch.id)
    return BranchRead.model_validate(branch)


@router.patch("/{branch_id}", name="organizations_update_branch", responses=CONFLICT_RESPONSES)
async def update_branch(
    branch_id: uuid.UUID, payload: BranchUpdate, session: DbSession, access: CanManageBranches
) -> BranchRead:
    branch = await BranchService(session, access).update(branch_id, payload)
    return BranchRead.model_validate(branch)


@router.post(
    "/{branch_id}/actions/activate",
    name="organizations_activate_branch",
    responses=CONFLICT_RESPONSES,
)
async def activate_branch(
    branch_id: uuid.UUID, payload: ActionRequest, session: DbSession, access: CanManageBranches
) -> BranchRead:
    service = BranchService(session, access)
    branch = await service.activate(branch_id, payload.version)
    return BranchRead.model_validate(branch)


@router.post(
    "/{branch_id}/actions/deactivate",
    name="organizations_deactivate_branch",
    responses=CONFLICT_RESPONSES,
)
async def deactivate_branch(
    branch_id: uuid.UUID,
    payload: ActionRequest,
    session: DbSession,
    access: CanManageBranches,
    usage: ActiveUsage,
) -> BranchRead:
    """Active departments limited to the branch must be moved or deactivated first."""
    service = BranchService(session, access)
    branch = await service.deactivate(branch_id, payload.version, usage)
    return BranchRead.model_validate(branch)


@router.delete(
    "/{branch_id}",
    name="organizations_delete_branch",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_branch(
    branch_id: uuid.UUID, session: DbSession, access: CanManageBranches
) -> None:
    """Only a branch that nothing refers to can be deleted; otherwise deactivate it."""
    await BranchService(session, access).delete(branch_id)
