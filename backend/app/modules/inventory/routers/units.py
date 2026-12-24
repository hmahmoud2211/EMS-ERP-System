"""Units of measure: `/units-of-measure` (D-161). Any member of the organization reads the
list, as other modules count in them too (D-172)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.modules.inventory.repositories.specs import UNIT_SPEC
from app.modules.inventory.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanManageProducts,
    IsMember,
)
from app.modules.inventory.schemas.catalogs import UnitCreate, UnitRead, UnitUpdate
from app.modules.inventory.services.catalogs import UnitReader, UnitService
from app.shared.http import set_location
from app.shared.schemas.base import ActionRequest
from app.shared.schemas.pagination import ListResponse
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/units-of-measure", tags=TAGS)
list_query = ListQueryDependency(UNIT_SPEC)
ITEM = "/{unit_id}"


@router.get("", name="inventory_list_units", openapi_extra=list_query.openapi_extra)
async def list_units(
    session: DbSession, member: IsMember, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[UnitRead]:
    page = await UnitReader(session, member).page(query)
    return ListResponse[UnitRead].from_page(page, UnitRead)


@router.post(
    "",
    name="inventory_create_unit",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_unit(
    payload: UnitCreate,
    session: DbSession,
    access: CanManageProducts,
    request: Request,
    response: Response,
) -> UnitRead:
    record = await UnitService(session, access).create(payload)
    set_location(request, response, "inventory_get_unit", unit_id=record.id)
    return UnitRead.model_validate(record)


@router.get(ITEM, name="inventory_get_unit")
async def get_unit(unit_id: uuid.UUID, session: DbSession, member: IsMember) -> UnitRead:
    return UnitRead.model_validate(await UnitReader(session, member).get(unit_id))


@router.patch(ITEM, name="inventory_update_unit", responses=CONFLICT_RESPONSES)
async def update_unit(
    unit_id: uuid.UUID, payload: UnitUpdate, session: DbSession, access: CanManageProducts
) -> UnitRead:
    """Its decimal places never change: quantities rely on them."""
    record = await UnitService(session, access).update(unit_id, payload)
    return UnitRead.model_validate(record)


@router.delete(
    ITEM,
    name="inventory_delete_unit",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_unit(unit_id: uuid.UUID, session: DbSession, access: CanManageProducts) -> None:
    """One that nothing refers to: `409 record_in_use` otherwise."""
    await UnitService(session, access).delete(unit_id)


@router.post(
    f"{ITEM}/actions/activate", name="inventory_activate_unit", responses=CONFLICT_RESPONSES
)
async def activate_unit(
    unit_id: uuid.UUID, payload: ActionRequest, session: DbSession, access: CanManageProducts
) -> UnitRead:
    record = await UnitService(session, access).activate(unit_id, payload.version)
    return UnitRead.model_validate(record)


@router.post(
    f"{ITEM}/actions/deactivate", name="inventory_deactivate_unit", responses=CONFLICT_RESPONSES
)
async def deactivate_unit(
    unit_id: uuid.UUID, payload: ActionRequest, session: DbSession, access: CanManageProducts
) -> UnitRead:
    """It can't be newly chosen, and stays on the products that have it."""
    record = await UnitService(session, access).deactivate(unit_id, payload.version)
    return UnitRead.model_validate(record)
