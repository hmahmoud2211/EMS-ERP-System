"""Requests for quotation: `/rfqs` (D-168)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.core.permissions import AccessContext, require_permission
from app.modules.procurement import permissions
from app.modules.procurement.repositories.specs import RFQ_SPEC
from app.modules.procurement.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanView,
    ManageRfqs,
    QuotedPrices,
    rfq_desk,
)
from app.modules.procurement.schemas.quotations import QuotationComparison
from app.modules.procurement.schemas.rfqs import (
    RfqCancel,
    RfqCreate,
    RfqDecline,
    RfqListItem,
    RfqRead,
    RfqSelect,
    RfqSend,
    RfqSupplierWrite,
    RfqUpdate,
)
from app.modules.procurement.services.quotation_views import comparison_read
from app.modules.procurement.services.rfq_desk import RfqDesk, for_the_organization
from app.modules.procurement.services.rfq_suppliers import RfqSuppliers
from app.modules.procurement.services.rfq_views import rfq_items, rfq_read
from app.modules.procurement.services.rfqs import Rfqs
from app.modules.procurement.services.selection import select_quotation
from app.shared.http import set_location
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency
from app.shared.services.records import found

router = APIRouter(prefix="/rfqs", tags=TAGS)
list_query = ListQueryDependency(RFQ_SPEC)
ITEM = "/{rfq_id}"
SUPPLIER = f"{ITEM}/suppliers/{{asked_id}}"

_CanSelect = Annotated[AccessContext, Depends(require_permission(permissions.QUOTATIONS_COMPARE))]


def _view(session: DbSession, access: CanView, request: Request) -> RfqDesk:
    return rfq_desk(session, access, request)


def _select(session: DbSession, access: _CanSelect, request: Request) -> RfqDesk:
    return for_the_organization(rfq_desk(session, access, request), access)


ViewRfqs = Annotated[RfqDesk, Depends(_view)]
SelectRfqs = Annotated[RfqDesk, Depends(_select)]


@router.get("", name="procurement_list_rfqs", openapi_extra=list_query.openapi_extra)
async def list_rfqs(
    desk: ViewRfqs, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[RfqListItem]:
    """Those for the purchase requests that the caller's grant reaches."""
    page = await desk.page(query)
    return listed(page, await rfq_items(desk, page.items))


@router.post(
    "",
    name="procurement_create_rfq",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_rfq(
    payload: RfqCreate, desk: ManageRfqs, request: Request, response: Response
) -> RfqRead:
    """A draft, for an approved purchase request (`409 procurement.request_not_approved`)."""
    created = await Rfqs(desk).create(payload)
    set_location(request, response, "procurement_get_rfq", rfq_id=created.id)
    return await rfq_read(desk, created)


@router.get(ITEM, name="procurement_get_rfq")
async def get_rfq(rfq_id: uuid.UUID, desk: ViewRfqs) -> RfqRead:
    """Without the prices, which are in its comparison."""
    return await rfq_read(desk, found(await desk.seen(rfq_id)))


@router.patch(ITEM, name="procurement_update_rfq", responses=CONFLICT_RESPONSES)
async def update_rfq(rfq_id: uuid.UUID, payload: RfqUpdate, desk: ManageRfqs) -> RfqRead:
    """While it is a draft. Once sent, only its last day to answer changes."""
    return await rfq_read(desk, await Rfqs(desk).update(rfq_id, payload))


@router.delete(
    ITEM,
    name="procurement_delete_rfq",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_rfq(rfq_id: uuid.UUID, desk: ManageRfqs) -> None:
    """A draft."""
    await Rfqs(desk).delete(rfq_id)


@router.post(
    f"{ITEM}/suppliers",
    name="procurement_add_rfq_supplier",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def add_supplier(rfq_id: uuid.UUID, payload: RfqSupplierWrite, desk: ManageRfqs) -> RfqRead:
    """Also once it is sent, until a quotation is selected."""
    return await rfq_read(desk, await RfqSuppliers(desk).add(rfq_id, payload))


@router.delete(
    SUPPLIER,
    name="procurement_remove_rfq_supplier",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def remove_supplier(rfq_id: uuid.UUID, asked_id: uuid.UUID, desk: ManageRfqs) -> None:
    """From a draft. One that was asked stays."""
    await RfqSuppliers(desk).remove(rfq_id, asked_id)


@router.post(
    f"{SUPPLIER}/actions/decline",
    name="procurement_decline_rfq_supplier",
    responses=CONFLICT_RESPONSES,
)
async def decline(
    rfq_id: uuid.UUID, asked_id: uuid.UUID, payload: RfqDecline, desk: ManageRfqs
) -> RfqRead:
    """The supplier won't quote. A quotation written down after all undoes it."""
    return await rfq_read(desk, await RfqSuppliers(desk).decline(rfq_id, asked_id, payload))


@router.post(f"{ITEM}/actions/send", name="procurement_send_rfq", responses=CONFLICT_RESPONSES)
async def send_rfq(rfq_id: uuid.UUID, payload: RfqSend, desk: ManageRfqs) -> RfqRead:
    """Says that the suppliers were asked. The system transmits nothing to them."""
    return await rfq_read(desk, await Rfqs(desk).send(rfq_id, payload))


@router.post(f"{ITEM}/actions/cancel", name="procurement_cancel_rfq", responses=CONFLICT_RESPONSES)
async def cancel_rfq(rfq_id: uuid.UUID, payload: RfqCancel, desk: ManageRfqs) -> RfqRead:
    """One that was sent, and that nothing came of."""
    return await rfq_read(desk, await Rfqs(desk).cancel(rfq_id, payload))


@router.get(f"{ITEM}/comparison", name="procurement_compare_quotations")
async def compare_quotations(rfq_id: uuid.UUID, desk: QuotedPrices) -> QuotationComparison:
    """The quotations side by side, in one currency."""
    return await comparison_read(desk, found(await desk.rfqs.get(rfq_id)))


@router.post(
    f"{ITEM}/actions/select", name="procurement_select_quotation", responses=CONFLICT_RESPONSES
)
async def select(rfq_id: uuid.UUID, payload: RfqSelect, desk: SelectRfqs) -> RfqRead:
    """Closes it. `409 version_conflict` when a quotation changed since it was compared. Another
    quotation of a closed one may be selected in place of the first."""
    return await rfq_read(desk, await select_quotation(desk, rfq_id, payload))
