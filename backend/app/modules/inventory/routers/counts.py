"""Counts of a warehouse: `/inventory-counts` (D-163). What differs waits for somebody else as an
adjustment (SoD-08)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.modules.inventory.repositories.control_specs import COUNT_LINE_SPEC, COUNT_SPEC
from app.modules.inventory.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanCountStock,
    CanView,
)
from app.modules.inventory.schemas.counts import (
    CountLineRead,
    CountLinesPut,
    CountLinesRead,
    InventoryCountCreate,
    InventoryCountListItem,
    InventoryCountRead,
)
from app.modules.inventory.services.adjustment_views import CountViews
from app.modules.inventory.services.count_lines import CountLines
from app.modules.inventory.services.counts import CountService
from app.shared.http import set_location
from app.shared.schemas.base import ActionRequest
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/inventory-counts", tags=TAGS)
list_query = ListQueryDependency(COUNT_SPEC)
line_query = ListQueryDependency(COUNT_LINE_SPEC)
ITEM = "/{count_id}"


@router.get("", name="inventory_list_counts", openapi_extra=list_query.openapi_extra)
async def list_counts(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[InventoryCountListItem]:
    page = await CountService(session, access).page(query)
    return listed(page, await CountViews(session, access).items(page.items))


@router.post(
    "",
    name="inventory_create_count",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_count(
    payload: InventoryCountCreate,
    session: DbSession,
    access: CanCountStock,
    request: Request,
    response: Response,
) -> InventoryCountRead:
    """With a line for everything that should be there. `409 inventory.count_in_progress` while
    the warehouse has another, or while the last one's differences wait for a decision."""
    record = await CountService(session, access).create(payload)
    set_location(request, response, "inventory_get_count", count_id=record.id)
    return await CountViews(session, access).read(record)


@router.get(ITEM, name="inventory_get_count")
async def get_count(count_id: uuid.UUID, session: DbSession, access: CanView) -> InventoryCountRead:
    record = await CountService(session, access).get(count_id)
    return await CountViews(session, access).read(record)


@router.get(
    f"{ITEM}/lines", name="inventory_list_count_lines", openapi_extra=line_query.openapi_extra
)
async def list_count_lines(
    count_id: uuid.UUID,
    session: DbSession,
    access: CanView,
    query: Annotated[ListQuery, Depends(line_query)],
) -> ListResponse[CountLineRead]:
    """Bin by bin. What the ledger expects shows once the count isn't open any more."""
    count, page = await CountLines(session, access).page(count_id, query)
    return listed(page, await CountViews(session, access).lines(count, page.items))


@router.put(f"{ITEM}/lines", name="inventory_put_count_lines", responses=CONFLICT_RESPONSES)
async def put_count_lines(
    count_id: uuid.UUID, payload: CountLinesPut, session: DbSession, access: CanCountStock
) -> CountLinesRead:
    """What was seen, also where nothing was expected. Several people may count at once."""
    count, lines = await CountLines(session, access).put(count_id, payload)
    return CountLinesRead(lines=await CountViews(session, access).lines(count, lines))


@router.post(
    f"{ITEM}/actions/complete",
    name="inventory_complete_count",
    responses=CONFLICT_RESPONSES,
)
async def complete_count(
    count_id: uuid.UUID, payload: ActionRequest, session: DbSession, access: CanCountStock
) -> InventoryCountRead:
    """`409 inventory.count_incomplete` while a line isn't counted. The differences become an
    adjustment, which somebody else approves."""
    record = await CountService(session, access).complete(count_id, payload.version)
    return await CountViews(session, access).read(record)


@router.post(
    f"{ITEM}/actions/cancel",
    name="inventory_cancel_count",
    responses=CONFLICT_RESPONSES,
)
async def cancel_count(
    count_id: uuid.UUID, payload: ActionRequest, session: DbSession, access: CanCountStock
) -> InventoryCountRead:
    """Nothing comes of it."""
    record = await CountService(session, access).cancel(count_id, payload.version)
    return await CountViews(session, access).read(record)
