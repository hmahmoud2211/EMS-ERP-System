"""Quotations: `/quotations` (D-126). The scope of the caller's permission says whose.

Costs and margins are left out of responses where `sales.quotations.cost_view` doesn't cover the
quotation's owner.
"""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.modules.sales.permissions import VIEW
from app.modules.sales.repositories.specs import QUOTATION_SPEC
from app.modules.sales.repositories.summary import sums_by_status
from app.modules.sales.routers.common import (
    CONFLICT_RESPONSES,
    ITEM,
    TAGS,
    CreateDesk,
    DeleteDesk,
    ReadDesk,
    UpdateDesk,
    ViewDesk,
)
from app.modules.sales.schemas.quotations import (
    QuotationCreate,
    QuotationListItem,
    QuotationRead,
    QuotationUpdate,
    RevisionList,
    RevisionRead,
)
from app.modules.sales.schemas.summary import QuotationSummary
from app.modules.sales.services.quotations import QuotationService
from app.modules.sales.services.summary import quotation_summary
from app.modules.sales.services.views import QuotationViews
from app.shared.http import set_location
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(tags=TAGS)
list_query = ListQueryDependency(QUOTATION_SPEC)


@router.get("/quotations", name="sales_list_quotations", openapi_extra=list_query.openapi_extra)
async def list_quotations(
    desk: ViewDesk,
    query: Annotated[ListQuery, Depends(list_query)],
) -> ListResponse[QuotationListItem]:
    page = await desk.page(query)
    return listed(page, await QuotationViews(desk).list_items(page.items))


@router.get(
    "/quotations/summary",
    name="sales_summarize_quotations",
    openapi_extra=list_query.openapi_extra,
)
async def summarize(
    desk: ViewDesk, query: Annotated[ListQuery, Depends(list_query)]
) -> QuotationSummary:
    """How many quotations are in each status, and what they come to: over all that the list would
    show with the same filters and search. Sorting and paging make no difference."""
    visible = desk.quotations.scoped(await desk.owned(VIEW))
    return quotation_summary(await sums_by_status(desk.session, visible, query))


@router.post(
    "/quotations",
    name="sales_create_quotation",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
    response_model_exclude_unset=True,
)
async def create_quotation(
    payload: QuotationCreate,
    desk: CreateDesk,
    request: Request,
    response: Response,
) -> QuotationRead:
    """Its first revision, a draft with no lines yet. Another owner must be somebody whose
    quotations the caller may create."""
    quotation = await QuotationService(desk).create(payload)
    set_location(request, response, "sales_get_quotation", quotation_id=quotation.id)
    return await QuotationViews(desk).read(quotation)


@router.get(ITEM, name="sales_get_quotation", response_model_exclude_unset=True)
async def get_quotation(quotation_id: uuid.UUID, desk: ReadDesk) -> QuotationRead:
    """Also for its approvers, while its approval is in progress."""
    return await QuotationViews(desk).read(await desk.to_read(quotation_id))


@router.patch(
    ITEM,
    name="sales_update_quotation",
    responses=CONFLICT_RESPONSES,
    response_model_exclude_unset=True,
)
async def update_quotation(
    quotation_id: uuid.UUID,
    payload: QuotationUpdate,
    desk: UpdateDesk,
) -> QuotationRead:
    quotation = await QuotationService(desk).update(quotation_id, payload)
    return await QuotationViews(desk).read(quotation)


@router.delete(
    ITEM,
    name="sales_delete_quotation",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_quotation(quotation_id: uuid.UUID, desk: DeleteDesk) -> None:
    """One never sent for approval. `409 sales.quotation_submitted` afterwards: it is kept."""
    await QuotationService(desk).delete(quotation_id)


@router.get(f"{ITEM}/revisions", name="sales_list_quotation_revisions")
async def list_revisions(quotation_id: uuid.UUID, desk: ReadDesk) -> RevisionList:
    return await QuotationViews(desk).history(await desk.to_read(quotation_id))


@router.get(
    f"{ITEM}/revisions/{{revision_no}}",
    name="sales_get_quotation_revision",
    response_model_exclude_unset=True,
)
async def get_revision(quotation_id: uuid.UUID, revision_no: int, desk: ReadDesk) -> RevisionRead:
    """Each one as it was sent for approval, approved, sent, and answered."""
    return await QuotationViews(desk).numbered(await desk.to_read(quotation_id), revision_no)
