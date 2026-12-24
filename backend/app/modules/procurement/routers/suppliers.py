"""Suppliers and the approved list: `/suppliers` (D-166)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, Response, status

from app.modules.organizations.interface import RecordStatus
from app.modules.procurement.enums import SupplierApproval
from app.modules.procurement.repositories.specs import SUPPLIER_SPEC
from app.modules.procurement.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    ApproveDesk,
    ManageDesk,
    ViewDesk,
)
from app.modules.procurement.schemas.suppliers import (
    SupplierApprove,
    SupplierCreate,
    SupplierListItem,
    SupplierRead,
    SupplierRefuse,
    SupplierUpdate,
)
from app.modules.procurement.services.suppliers import SupplierService
from app.modules.procurement.services.views import ProcurementViews
from app.shared.http import set_location
from app.shared.schemas.base import ActionRequest
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/suppliers", tags=TAGS)
list_query = ListQueryDependency(SUPPLIER_SPEC, besides=("category_id",))
ITEM = "/{supplier_id}"


@router.get("", name="procurement_list_suppliers", openapi_extra=list_query.openapi_extra)
async def list_suppliers(
    desk: ViewDesk,
    query: Annotated[ListQuery, Depends(list_query)],
    category_id: Annotated[uuid.UUID | None, Query(description="Only those in it")] = None,
) -> ListResponse[SupplierListItem]:
    """`approval_status=approved` is the approved list."""
    page = await SupplierService(desk).page(query, category_id)
    return listed(page, await ProcurementViews(desk).supplier_items(page.items))


@router.post(
    "",
    name="procurement_create_supplier",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_supplier(
    payload: SupplierCreate, desk: ManageDesk, request: Request, response: Response
) -> SupplierRead:
    """`409 procurement.supplier_exists` when one of this name is kept already."""
    supplier = await SupplierService(desk).create(payload)
    set_location(request, response, "procurement_get_supplier", supplier_id=supplier.id)
    return await ProcurementViews(desk).supplier(supplier)


@router.get(ITEM, name="procurement_get_supplier")
async def get_supplier(supplier_id: uuid.UUID, desk: ViewDesk) -> SupplierRead:
    return await ProcurementViews(desk).supplier(await desk.to_read(supplier_id))


@router.patch(ITEM, name="procurement_update_supplier", responses=CONFLICT_RESPONSES)
async def update_supplier(
    supplier_id: uuid.UUID, payload: SupplierUpdate, desk: ManageDesk
) -> SupplierRead:
    supplier = await SupplierService(desk).update(supplier_id, payload)
    return await ProcurementViews(desk).supplier(supplier)


@router.delete(
    ITEM,
    name="procurement_delete_supplier",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_supplier(supplier_id: uuid.UUID, desk: ManageDesk) -> None:
    """One entered by mistake: `409 record_in_use` once it has a bank account or documents, or
    anything else names it."""
    await SupplierService(desk).delete(supplier_id)


@router.post(
    f"{ITEM}/actions/activate", name="procurement_activate_supplier", responses=CONFLICT_RESPONSES
)
async def activate_supplier(
    supplier_id: uuid.UUID, payload: ActionRequest, desk: ManageDesk
) -> SupplierRead:
    service = SupplierService(desk)
    supplier = await service.set_status(supplier_id, RecordStatus.ACTIVE, payload.version)
    return await ProcurementViews(desk).supplier(supplier)


@router.post(
    f"{ITEM}/actions/deactivate",
    name="procurement_deactivate_supplier",
    responses=CONFLICT_RESPONSES,
)
async def deactivate_supplier(
    supplier_id: uuid.UUID, payload: ActionRequest, desk: ManageDesk
) -> SupplierRead:
    """It can't be newly chosen, and stays where it is named."""
    service = SupplierService(desk)
    supplier = await service.set_status(supplier_id, RecordStatus.INACTIVE, payload.version)
    return await ProcurementViews(desk).supplier(supplier)


@router.post(
    f"{ITEM}/actions/approve", name="procurement_approve_supplier", responses=CONFLICT_RESPONSES
)
async def approve_supplier(
    supplier_id: uuid.UUID, payload: SupplierApprove, desk: ApproveDesk
) -> SupplierRead:
    """Puts it on the approved list."""
    supplier = await SupplierService(desk).decide(
        supplier_id, SupplierApproval.APPROVED, payload.version, payload.note
    )
    return await ProcurementViews(desk).supplier(supplier)


@router.post(
    f"{ITEM}/actions/refuse", name="procurement_refuse_supplier", responses=CONFLICT_RESPONSES
)
async def refuse_supplier(
    supplier_id: uuid.UUID, payload: SupplierRefuse, desk: ApproveDesk
) -> SupplierRead:
    """Takes it off the approved list, or says that it isn't put on it, and why."""
    supplier = await SupplierService(desk).decide(
        supplier_id, SupplierApproval.REFUSED, payload.version, payload.note
    )
    return await ProcurementViews(desk).supplier(supplier)
