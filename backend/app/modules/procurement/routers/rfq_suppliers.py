"""The suppliers that a request for quotation asks: `/rfqs/{rfq_id}/suppliers` (D-168)."""

import uuid

from fastapi import APIRouter, status

from app.modules.procurement.routers.common import CONFLICT_RESPONSES, TAGS, ManageRfqs
from app.modules.procurement.schemas.rfqs import RfqDecline, RfqRead, RfqSupplierWrite
from app.modules.procurement.services.rfq_suppliers import RfqSuppliers
from app.modules.procurement.services.rfq_views import rfq_read

router = APIRouter(prefix="/rfqs/{rfq_id}/suppliers", tags=TAGS)
ITEM = "/{asked_id}"


@router.post(
    "",
    name="procurement_add_rfq_supplier",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def add_supplier(rfq_id: uuid.UUID, payload: RfqSupplierWrite, desk: ManageRfqs) -> RfqRead:
    """Also once it is sent, until a quotation is selected."""
    return await rfq_read(desk, await RfqSuppliers(desk).add(rfq_id, payload))


@router.delete(
    ITEM,
    name="procurement_remove_rfq_supplier",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def remove_supplier(rfq_id: uuid.UUID, asked_id: uuid.UUID, desk: ManageRfqs) -> None:
    """From a draft. One that was asked stays."""
    await RfqSuppliers(desk).remove(rfq_id, asked_id)


@router.post(
    f"{ITEM}/actions/decline",
    name="procurement_decline_rfq_supplier",
    responses=CONFLICT_RESPONSES,
)
async def decline(
    rfq_id: uuid.UUID, asked_id: uuid.UUID, payload: RfqDecline, desk: ManageRfqs
) -> RfqRead:
    """The supplier won't quote. A quotation written down after all undoes it."""
    return await rfq_read(desk, await RfqSuppliers(desk).decline(rfq_id, asked_id, payload))
