"""Warehouses: `/warehouses` (D-162). A branch's grant sees and sets up the branch's own."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.modules.inventory.repositories.stock_specs import WAREHOUSE_SPEC
from app.modules.inventory.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanManageWarehouses,
    CanView,
)
from app.modules.inventory.schemas.warehouses import (
    WarehouseCreate,
    WarehouseRead,
    WarehouseUpdate,
)
from app.modules.inventory.services.warehouse_views import warehouse_reads
from app.modules.inventory.services.warehouses import WarehouseService
from app.modules.organizations.interface import RecordStatus
from app.shared.http import set_location
from app.shared.schemas.base import ActionRequest
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/warehouses", tags=TAGS)
list_query = ListQueryDependency(WAREHOUSE_SPEC)
ITEM = "/{warehouse_id}"


@router.get("", name="inventory_list_warehouses", openapi_extra=list_query.openapi_extra)
async def list_warehouses(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[WarehouseRead]:
    """Those that the caller's grant reaches: a branch's grant, the branch's."""
    page = await WarehouseService(session, access).page(query)
    return listed(page, await warehouse_reads(session, access.organization_id, page.items))


@router.post(
    "",
    name="inventory_create_warehouse",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_warehouse(
    payload: WarehouseCreate,
    session: DbSession,
    access: CanManageWarehouses,
    request: Request,
    response: Response,
) -> WarehouseRead:
    """In a branch that the caller's grant reaches, with a first bin, `MAIN`."""
    warehouse = await WarehouseService(session, access).create(payload)
    set_location(request, response, "inventory_get_warehouse", warehouse_id=warehouse.id)
    [read] = await warehouse_reads(session, access.organization_id, [warehouse])
    return read


@router.get(ITEM, name="inventory_get_warehouse")
async def get_warehouse(
    warehouse_id: uuid.UUID, session: DbSession, access: CanView
) -> WarehouseRead:
    warehouse = await WarehouseService(session, access).get(warehouse_id)
    [read] = await warehouse_reads(session, access.organization_id, [warehouse])
    return read


@router.patch(ITEM, name="inventory_update_warehouse", responses=CONFLICT_RESPONSES)
async def update_warehouse(
    warehouse_id: uuid.UUID,
    payload: WarehouseUpdate,
    session: DbSession,
    access: CanManageWarehouses,
) -> WarehouseRead:
    """It stays with its branch."""
    warehouse = await WarehouseService(session, access).update(warehouse_id, payload)
    [read] = await warehouse_reads(session, access.organization_id, [warehouse])
    return read


@router.delete(
    ITEM,
    name="inventory_delete_warehouse",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_warehouse(
    warehouse_id: uuid.UUID, session: DbSession, access: CanManageWarehouses
) -> None:
    """One set up by mistake, with its bins. `409 record_in_use` once stock went through it."""
    await WarehouseService(session, access).delete(warehouse_id)


@router.post(
    f"{ITEM}/actions/activate",
    name="inventory_activate_warehouse",
    responses=CONFLICT_RESPONSES,
)
async def activate_warehouse(
    warehouse_id: uuid.UUID,
    payload: ActionRequest,
    session: DbSession,
    access: CanManageWarehouses,
) -> WarehouseRead:
    service = WarehouseService(session, access)
    warehouse = await service.set_status(warehouse_id, RecordStatus.ACTIVE, payload.version)
    [read] = await warehouse_reads(session, access.organization_id, [warehouse])
    return read


@router.post(
    f"{ITEM}/actions/deactivate",
    name="inventory_deactivate_warehouse",
    responses=CONFLICT_RESPONSES,
)
async def deactivate_warehouse(
    warehouse_id: uuid.UUID,
    payload: ActionRequest,
    session: DbSession,
    access: CanManageWarehouses,
) -> WarehouseRead:
    """`409 inventory.holds_stock` while something is in it."""
    service = WarehouseService(session, access)
    warehouse = await service.set_status(warehouse_id, RecordStatus.INACTIVE, payload.version)
    [read] = await warehouse_reads(session, access.organization_id, [warehouse])
    return read
