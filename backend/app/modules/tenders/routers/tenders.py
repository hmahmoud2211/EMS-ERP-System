"""Tenders: `/tenders` (D-129). The scope of the caller's permission says whose."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.modules.tenders.repositories.specs import TENDER_SPEC
from app.modules.tenders.routers.common import (
    CONFLICT_RESPONSES,
    ITEM,
    TAGS,
    CreateDesk,
    DeleteDesk,
    UpdateDesk,
    ViewDesk,
)
from app.modules.tenders.schemas.tenders import (
    TenderCreate,
    TenderListItem,
    TenderRead,
    TenderUpdate,
)
from app.modules.tenders.services.tenders import TenderService
from app.modules.tenders.services.views import TenderViews
from app.shared.http import set_location
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(tags=TAGS)
list_query = ListQueryDependency(TENDER_SPEC)


@router.get("/tenders", name="tenders_list_tenders", openapi_extra=list_query.openapi_extra)
async def list_tenders(
    desk: ViewDesk,
    query: Annotated[ListQuery, Depends(list_query)],
) -> ListResponse[TenderListItem]:
    """The soonest submission deadline first."""
    page = await desk.page(query)
    return listed(page, await TenderViews(desk).list_items(page.items))


@router.post(
    "/tenders",
    name="tenders_create_tender",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_tender(
    payload: TenderCreate,
    desk: CreateDesk,
    request: Request,
    response: Response,
) -> TenderRead:
    """Open, with its submission deadline."""
    tender = await TenderService(desk).create(payload)
    set_location(request, response, "tenders_get_tender", tender_id=tender.id)
    return await TenderViews(desk).read(tender)


@router.get(ITEM, name="tenders_get_tender")
async def get_tender(tender_id: uuid.UUID, desk: ViewDesk) -> TenderRead:
    return await TenderViews(desk).read(await desk.to_read(tender_id))


@router.patch(ITEM, name="tenders_update_tender", responses=CONFLICT_RESPONSES)
async def update_tender(
    tender_id: uuid.UUID,
    payload: TenderUpdate,
    desk: UpdateDesk,
) -> TenderRead:
    """The owner at any time; the rest, the offers among them, while it is open."""
    tender = await TenderService(desk).update(tender_id, payload)
    return await TenderViews(desk).read(tender)


@router.delete(
    ITEM,
    name="tenders_delete_tender",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_tender(tender_id: uuid.UUID, desk: DeleteDesk) -> None:
    """An open one without documents. `409 tenders.tender_kept` otherwise."""
    await TenderService(desk).delete(tender_id)
