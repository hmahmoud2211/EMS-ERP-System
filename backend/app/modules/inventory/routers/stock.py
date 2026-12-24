"""What is in stock: on hand, the ledger, lots, and serial numbers (D-162). A branch's grant sees
the branch's warehouses, an organization-wide one all of them."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.database import DbSession
from app.modules.inventory.repositories.stock_specs import (
    LOT_SPEC,
    MOVE_SPEC,
    ON_HAND_SPEC,
    SERIAL_SPEC,
)
from app.modules.inventory.routers.common import TAGS, CanView
from app.modules.inventory.schemas.moves import (
    ProductStockRead,
    SerialNumberRead,
    StockMoveListItem,
    StockOnHand,
)
from app.modules.inventory.schemas.operations import LotRead
from app.modules.inventory.services.stock import StockReader
from app.shared.schemas.pagination import ListResponse
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(tags=TAGS)
on_hand_query = ListQueryDependency(ON_HAND_SPEC)
move_query = ListQueryDependency(MOVE_SPEC)
lot_query = ListQueryDependency(LOT_SPEC)
serial_query = ListQueryDependency(SERIAL_SPEC)


@router.get("/stock", name="inventory_list_stock", openapi_extra=on_hand_query.openapi_extra)
async def list_stock(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(on_hand_query)]
) -> ListResponse[StockOnHand]:
    """What each bin has, by lot and by serial number. Empty bins aren't listed."""
    return await StockReader(session, access).on_hand(query)


@router.get(
    "/products/{product_id}/stock",
    name="inventory_get_product_stock",
    response_model_exclude_unset=True,
)
async def get_product_stock(
    product_id: uuid.UUID, session: DbSession, access: CanView
) -> ProductStockRead:
    """How much of it each warehouse has. `average_cost` needs `inventory.valuation.view`, and is
    left out without it."""
    return await StockReader(session, access).of_product(product_id)


@router.get(
    "/stock-moves", name="inventory_list_stock_moves", openapi_extra=move_query.openapi_extra
)
async def list_stock_moves(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(move_query)]
) -> ListResponse[StockMoveListItem]:
    """The ledger, the newest first. Costs are on the operation."""
    return await StockReader(session, access).moves(query)


@router.get("/lots", name="inventory_list_lots", openapi_extra=lot_query.openapi_extra)
async def list_lots(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(lot_query)]
) -> ListResponse[LotRead]:
    page = await StockReader(session, access).lots(query)
    return ListResponse[LotRead].from_page(page, LotRead)


@router.get(
    "/serial-numbers",
    name="inventory_list_serial_numbers",
    openapi_extra=serial_query.openapi_extra,
)
async def list_serial_numbers(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(serial_query)]
) -> ListResponse[SerialNumberRead]:
    return await StockReader(session, access).serials(query)


@router.get("/serial-numbers/{serial_id}", name="inventory_get_serial_number")
async def get_serial_number(
    serial_id: uuid.UUID, session: DbSession, access: CanView
) -> SerialNumberRead:
    """Where it is. `/stock-moves?serial_id=` is where it has been."""
    return await StockReader(session, access).serial(serial_id)
