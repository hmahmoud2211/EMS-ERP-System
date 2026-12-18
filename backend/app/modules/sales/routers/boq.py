"""The bill of quantities of a quotation's current revision: `/quotations/{id}/sections` and
`/quotations/{id}/lines` (D-126). It changes while the revision is a draft or returned
(`409 sales.revision_locked`). Each change returns the quotation, with its new totals and version.
"""

import uuid

from fastapi import APIRouter, status

from app.modules.sales.routers.common import CONFLICT_RESPONSES, ITEM, TAGS, UpdateDesk
from app.modules.sales.schemas.boq import LineCreate, LineUpdate, SectionCreate, SectionUpdate
from app.modules.sales.schemas.quotations import QuotationRead
from app.modules.sales.services.boq import BoqService
from app.modules.sales.services.views import QuotationViews

router = APIRouter(prefix=ITEM, tags=TAGS)
SECTION = "/sections/{section_id}"
LINE = "/lines/{line_id}"


@router.post(
    "/sections",
    name="sales_add_section",
    status_code=status.HTTP_201_CREATED,
    response_model_exclude_unset=True,
    responses=CONFLICT_RESPONSES,
)
async def add_section(
    quotation_id: uuid.UUID, payload: SectionCreate, desk: UpdateDesk
) -> QuotationRead:
    """At most 50 (`409 sales.boq_full`)."""
    quotation = await BoqService(desk).add_section(quotation_id, payload)
    return await QuotationViews(desk).read(quotation)


@router.patch(
    SECTION,
    name="sales_update_section",
    response_model_exclude_unset=True,
    responses=CONFLICT_RESPONSES,
)
async def update_section(
    quotation_id: uuid.UUID, section_id: uuid.UUID, payload: SectionUpdate, desk: UpdateDesk
) -> QuotationRead:
    """`version` is the section's."""
    quotation = await BoqService(desk).update_section(quotation_id, section_id, payload)
    return await QuotationViews(desk).read(quotation)


@router.delete(
    SECTION,
    name="sales_remove_section",
    response_model_exclude_unset=True,
    responses=CONFLICT_RESPONSES,
)
async def remove_section(
    quotation_id: uuid.UUID, section_id: uuid.UUID, desk: UpdateDesk
) -> QuotationRead:
    """With its lines."""
    quotation = await BoqService(desk).remove_section(quotation_id, section_id)
    return await QuotationViews(desk).read(quotation)


@router.post(
    "/lines",
    name="sales_add_line",
    status_code=status.HTTP_201_CREATED,
    response_model_exclude_unset=True,
    responses=CONFLICT_RESPONSES,
)
async def add_line(quotation_id: uuid.UUID, payload: LineCreate, desk: UpdateDesk) -> QuotationRead:
    """At most 500 (`409 sales.boq_full`). A cost needs `sales.quotations.cost_view`."""
    quotation = await BoqService(desk).add_line(quotation_id, payload)
    return await QuotationViews(desk).read(quotation)


@router.patch(
    LINE, name="sales_update_line", response_model_exclude_unset=True, responses=CONFLICT_RESPONSES
)
async def update_line(
    quotation_id: uuid.UUID, line_id: uuid.UUID, payload: LineUpdate, desk: UpdateDesk
) -> QuotationRead:
    """`version` is the line's. A cost needs `sales.quotations.cost_view`."""
    quotation = await BoqService(desk).update_line(quotation_id, line_id, payload)
    return await QuotationViews(desk).read(quotation)


@router.delete(
    LINE, name="sales_remove_line", response_model_exclude_unset=True, responses=CONFLICT_RESPONSES
)
async def remove_line(
    quotation_id: uuid.UUID, line_id: uuid.UUID, desk: UpdateDesk
) -> QuotationRead:
    quotation = await BoqService(desk).remove_line(quotation_id, line_id)
    return await QuotationViews(desk).read(quotation)
