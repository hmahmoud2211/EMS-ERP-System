"""The bins of warehouses: `/storage-locations` (D-162). `?warehouse_id=` lists one's."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.modules.inventory.repositories.stock_specs import LOCATION_SPEC
from app.modules.inventory.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanManageWarehouses,
    CanView,
)
from app.modules.inventory.schemas.warehouses import (
    StorageLocationCreate,
    StorageLocationRead,
    StorageLocationUpdate,
)
from app.modules.inventory.services.warehouse_views import location_reads
from app.modules.inventory.services.warehouses import StorageLocationService
from app.modules.organizations.interface import RecordStatus
from app.shared.http import set_location
from app.shared.schemas.base import ActionRequest
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/storage-locations", tags=TAGS)
list_query = ListQueryDependency(LOCATION_SPEC)
ITEM = "/{storage_location_id}"


@router.get("", name="inventory_list_storage_locations", openapi_extra=list_query.openapi_extra)
async def list_storage_locations(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[StorageLocationRead]:
    """Those that the caller's grant reaches: a branch's grant, the branch's."""
    page = await StorageLocationService(session, access).page(query)
    return listed(page, await location_reads(session, access.organization_id, page.items))


@router.post(
    "",
    name="inventory_create_storage_location",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_storage_location(
    payload: StorageLocationCreate,
    session: DbSession,
    access: CanManageWarehouses,
    request: Request,
    response: Response,
) -> StorageLocationRead:
    """In a warehouse in use that the caller's grant reaches."""
    location = await StorageLocationService(session, access).create(payload)
    set_location(
        request, response, "inventory_get_storage_location", storage_location_id=location.id
    )
    [read] = await location_reads(session, access.organization_id, [location])
    return read


@router.get(ITEM, name="inventory_get_storage_location")
async def get_storage_location(
    storage_location_id: uuid.UUID, session: DbSession, access: CanView
) -> StorageLocationRead:
    location = await StorageLocationService(session, access).get(storage_location_id)
    [read] = await location_reads(session, access.organization_id, [location])
    return read


@router.patch(ITEM, name="inventory_update_storage_location", responses=CONFLICT_RESPONSES)
async def update_storage_location(
    storage_location_id: uuid.UUID,
    payload: StorageLocationUpdate,
    session: DbSession,
    access: CanManageWarehouses,
) -> StorageLocationRead:
    """It stays in its warehouse."""
    location = await StorageLocationService(session, access).update(storage_location_id, payload)
    [read] = await location_reads(session, access.organization_id, [location])
    return read


@router.delete(
    ITEM,
    name="inventory_delete_storage_location",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_storage_location(
    storage_location_id: uuid.UUID, session: DbSession, access: CanManageWarehouses
) -> None:
    """One set up by mistake. `409 record_in_use` once stock went through it."""
    await StorageLocationService(session, access).delete(storage_location_id)


@router.post(
    f"{ITEM}/actions/activate",
    name="inventory_activate_storage_location",
    responses=CONFLICT_RESPONSES,
)
async def activate_storage_location(
    storage_location_id: uuid.UUID,
    payload: ActionRequest,
    session: DbSession,
    access: CanManageWarehouses,
) -> StorageLocationRead:
    service = StorageLocationService(session, access)
    location = await service.set_status(storage_location_id, RecordStatus.ACTIVE, payload.version)
    [read] = await location_reads(session, access.organization_id, [location])
    return read


@router.post(
    f"{ITEM}/actions/deactivate",
    name="inventory_deactivate_storage_location",
    responses=CONFLICT_RESPONSES,
)
async def deactivate_storage_location(
    storage_location_id: uuid.UUID,
    payload: ActionRequest,
    session: DbSession,
    access: CanManageWarehouses,
) -> StorageLocationRead:
    """`409 inventory.holds_stock` while something is in it."""
    service = StorageLocationService(session, access)
    location = await service.set_status(storage_location_id, RecordStatus.INACTIVE, payload.version)
    [read] = await location_reads(session, access.organization_id, [location])
    return read
