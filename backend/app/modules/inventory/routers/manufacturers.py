"""Manufacturers: `/manufacturers` (D-161). Whoever sees the catalogue reads the list."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.modules.inventory.repositories.specs import MANUFACTURER_SPEC
from app.modules.inventory.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanManageProducts,
    CanView,
)
from app.modules.inventory.schemas.catalogs import (
    ManufacturerCreate,
    ManufacturerRead,
    ManufacturerUpdate,
)
from app.modules.inventory.services.catalogs import ManufacturerService
from app.shared.http import set_location
from app.shared.schemas.base import ActionRequest
from app.shared.schemas.pagination import ListResponse
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/manufacturers", tags=TAGS)
list_query = ListQueryDependency(MANUFACTURER_SPEC)
ITEM = "/{manufacturer_id}"


@router.get("", name="inventory_list_manufacturers", openapi_extra=list_query.openapi_extra)
async def list_manufacturers(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[ManufacturerRead]:
    page = await ManufacturerService(session, access).page(query)
    return ListResponse[ManufacturerRead].from_page(page, ManufacturerRead)


@router.post(
    "",
    name="inventory_create_manufacturer",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_manufacturer(
    payload: ManufacturerCreate,
    session: DbSession,
    access: CanManageProducts,
    request: Request,
    response: Response,
) -> ManufacturerRead:
    record = await ManufacturerService(session, access).create(payload)
    set_location(request, response, "inventory_get_manufacturer", manufacturer_id=record.id)
    return ManufacturerRead.model_validate(record)


@router.get(ITEM, name="inventory_get_manufacturer")
async def get_manufacturer(
    manufacturer_id: uuid.UUID, session: DbSession, access: CanView
) -> ManufacturerRead:
    return ManufacturerRead.model_validate(
        await ManufacturerService(session, access).get(manufacturer_id)
    )


@router.patch(ITEM, name="inventory_update_manufacturer", responses=CONFLICT_RESPONSES)
async def update_manufacturer(
    manufacturer_id: uuid.UUID,
    payload: ManufacturerUpdate,
    session: DbSession,
    access: CanManageProducts,
) -> ManufacturerRead:
    """A new name shows on every product that has it."""
    record = await ManufacturerService(session, access).update(manufacturer_id, payload)
    return ManufacturerRead.model_validate(record)


@router.delete(
    ITEM,
    name="inventory_delete_manufacturer",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_manufacturer(
    manufacturer_id: uuid.UUID, session: DbSession, access: CanManageProducts
) -> None:
    """One that nothing refers to: `409 record_in_use` otherwise."""
    await ManufacturerService(session, access).delete(manufacturer_id)


@router.post(
    f"{ITEM}/actions/activate", name="inventory_activate_manufacturer", responses=CONFLICT_RESPONSES
)
async def activate_manufacturer(
    manufacturer_id: uuid.UUID,
    payload: ActionRequest,
    session: DbSession,
    access: CanManageProducts,
) -> ManufacturerRead:
    record = await ManufacturerService(session, access).activate(manufacturer_id, payload.version)
    return ManufacturerRead.model_validate(record)


@router.post(
    f"{ITEM}/actions/deactivate",
    name="inventory_deactivate_manufacturer",
    responses=CONFLICT_RESPONSES,
)
async def deactivate_manufacturer(
    manufacturer_id: uuid.UUID,
    payload: ActionRequest,
    session: DbSession,
    access: CanManageProducts,
) -> ManufacturerRead:
    """It can't be newly chosen, and stays on the products that have it."""
    record = await ManufacturerService(session, access).deactivate(manufacturer_id, payload.version)
    return ManufacturerRead.model_validate(record)
