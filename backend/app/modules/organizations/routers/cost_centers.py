"""The cost centers of the active organization: `/api/v1/cost-centers`."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.modules.organizations.repositories.specs import COST_CENTER_SPEC
from app.modules.organizations.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanManageCostCenters,
    CanView,
)
from app.modules.organizations.schemas.cost_centers import (
    CostCenterCreate,
    CostCenterRead,
    CostCenterUpdate,
)
from app.modules.organizations.services.cost_centers import CostCenterService
from app.shared.http import set_location
from app.shared.schemas.base import ActionRequest
from app.shared.schemas.pagination import ListResponse
from app.shared.services.query import ListQuery, ListQueryDependency
from app.shared.services.usage import ActiveUsage

router = APIRouter(prefix="/cost-centers", tags=TAGS)
list_query = ListQueryDependency(COST_CENTER_SPEC)


@router.get("", name="organizations_list_cost_centers", openapi_extra=list_query.openapi_extra)
async def list_cost_centers(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[CostCenterRead]:
    """Filter on `parent_id__isnull=true` for the top level, or `parent_id=<id>` for children."""
    page = await CostCenterService(session, access).page(query)
    return ListResponse[CostCenterRead].from_page(page, CostCenterRead)


@router.get("/{cost_center_id}", name="organizations_get_cost_center")
async def get_cost_center(
    cost_center_id: uuid.UUID, session: DbSession, access: CanView
) -> CostCenterRead:
    cost_center = await CostCenterService(session, access).get(cost_center_id)
    return CostCenterRead.model_validate(cost_center)


@router.post(
    "",
    name="organizations_create_cost_center",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_cost_center(
    payload: CostCenterCreate,
    session: DbSession,
    access: CanManageCostCenters,
    request: Request,
    response: Response,
) -> CostCenterRead:
    cost_center = await CostCenterService(session, access).create(payload)
    set_location(request, response, "organizations_get_cost_center", cost_center_id=cost_center.id)
    return CostCenterRead.model_validate(cost_center)


@router.patch(
    "/{cost_center_id}", name="organizations_update_cost_center", responses=CONFLICT_RESPONSES
)
async def update_cost_center(
    cost_center_id: uuid.UUID,
    payload: CostCenterUpdate,
    session: DbSession,
    access: CanManageCostCenters,
) -> CostCenterRead:
    """Changing `parent_id` moves the cost center together with its whole subtree."""
    cost_center = await CostCenterService(session, access).update(cost_center_id, payload)
    return CostCenterRead.model_validate(cost_center)


@router.post(
    "/{cost_center_id}/actions/activate",
    name="organizations_activate_cost_center",
    responses=CONFLICT_RESPONSES,
)
async def activate_cost_center(
    cost_center_id: uuid.UUID,
    payload: ActionRequest,
    session: DbSession,
    access: CanManageCostCenters,
) -> CostCenterRead:
    """The cost center above it must be active."""
    service = CostCenterService(session, access)
    cost_center = await service.activate(cost_center_id, payload.version)
    return CostCenterRead.model_validate(cost_center)


@router.post(
    "/{cost_center_id}/actions/deactivate",
    name="organizations_deactivate_cost_center",
    responses=CONFLICT_RESPONSES,
)
async def deactivate_cost_center(
    cost_center_id: uuid.UUID,
    payload: ActionRequest,
    session: DbSession,
    access: CanManageCostCenters,
    usage: ActiveUsage,
) -> CostCenterRead:
    """Refused while active cost centers are under it, or active departments or records of other
    modules use it."""
    service = CostCenterService(session, access)
    cost_center = await service.deactivate(cost_center_id, payload.version, usage)
    return CostCenterRead.model_validate(cost_center)


@router.delete(
    "/{cost_center_id}",
    name="organizations_delete_cost_center",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_cost_center(
    cost_center_id: uuid.UUID, session: DbSession, access: CanManageCostCenters
) -> None:
    """Only a cost center that nothing refers to can be deleted; otherwise deactivate it."""
    await CostCenterService(session, access).delete(cost_center_id)
