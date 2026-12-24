"""Making purchase orders (D-169, BUSINESS_WORKFLOWS B6): from a selected quotation, or directly for
an approved purchase request."""

import uuid
from collections.abc import Mapping
from decimal import Decimal
from typing import Any

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.procurement.enums import PurchaseOrderStatus
from app.modules.procurement.exceptions import ProcurementError, procurement_error
from app.modules.procurement.models import (
    PurchaseOrder,
    PurchaseRequest,
    SupplierQuotation,
    SupplierSelection,
)
from app.modules.procurement.schemas.orders import PurchaseOrderCreate
from app.modules.procurement.services.desk import invalid
from app.modules.procurement.services.numbers import next_order_number
from app.modules.procurement.services.order_checks import check_delivery, check_supplier
from app.modules.procurement.services.order_desk import OrderDesk
from app.modules.procurement.services.order_lines import OrderLines
from app.modules.procurement.services.rfq_desk import ensure_approved
from app.shared.services.currencies import check_currency
from app.shared.services.records import found


class NewOrders:
    def __init__(self, desk: OrderDesk) -> None:
        self.desk = desk
        self.session = desk.session
        self.lines = OrderLines(desk)

    async def create(self, payload: PurchaseOrderCreate) -> PurchaseOrder:
        desk = self.desk
        _check_origin(payload)
        values = payload.model_dump(exclude={"rfq_id", "purchase_request_id", "lines"})
        if payload.rfq_id is not None:
            request, quotation = await self._selected(payload.rfq_id)
            values |= _as_quoted(quotation, values)
        else:
            request = await self._request(payload.purchase_request_id)
            await check_currency(self.session, payload.currency_code)
        values["title"] = payload.title or request.title
        values["delivery_cost"] = values["delivery_cost"] or Decimal(0)
        await check_supplier(desk, values["supplier_id"])
        order = PurchaseOrder(
            id=uuid.uuid7(),
            organization_id=desk.organization_id,
            number=await next_order_number(self.session, desk.organization_id),
            purchase_request_id=request.id,
            made_by_id=desk.user_id,
            status=PurchaseOrderStatus.DRAFT,
            lines_total=Decimal(0),
            total=values["delivery_cost"],
            **values,
        )
        await check_delivery(desk, order, values)
        await self.lines.write(order, payload.lines)
        return await desk.committed(order)

    async def _request(self, request_id: uuid.UUID | None) -> PurchaseRequest:
        """Locked, so that orders for it wait for each other, and it isn't cancelled meanwhile."""
        request = None
        if request_id is not None:
            request = await self.desk.requests.requests.get(request_id, lock=True)
        if request is None:
            raise invalid("purchase_request_id")
        ensure_approved(request)
        return request

    async def _selected(self, rfq_id: uuid.UUID) -> tuple[PurchaseRequest, SupplierQuotation]:
        sourcing = self.desk.sourcing
        if await sourcing.rfqs.get(rfq_id) is None:
            raise invalid("rfq_id")
        rfq = await sourcing.to_change(rfq_id)
        selection = await sourcing.selections.one(SupplierSelection.rfq_id == rfq_id)
        if selection is None:
            raise procurement_error(ProcurementError.QUOTATION_NOT_SELECTED)
        request = await self._request(rfq.purchase_request_id)
        return request, found(await sourcing.quotations.get(selection.quotation_id))


def _check_origin(payload: PurchaseOrderCreate) -> None:
    """A selected quotation says whose it is and in which currency. An order without one says
    everything itself."""
    required, unwanted = ["purchase_request_id", "supplier_id", "currency_code", "lines"], []
    if payload.rfq_id is not None:
        required, unwanted = [], ["purchase_request_id", "supplier_id", "currency_code"]
    details = [
        field_detail(name, FieldErrorCode.REQUIRED)
        for name in required
        if getattr(payload, name) is None
    ]
    details += [
        field_detail(name, FieldErrorCode.INVALID_CHOICE)
        for name in unwanted
        if getattr(payload, name) is not None
    ]
    if details:
        raise AppError(ErrorCode.VALIDATION_ERROR, details=details)


def _as_quoted(quotation: SupplierQuotation, given: Mapping[str, Any]) -> dict[str, Any]:
    values: dict[str, Any] = {
        "supplier_id": quotation.supplier_id,
        "quotation_id": quotation.id,
        "currency_code": quotation.currency_code,
    }
    for name in ("delivery_cost", "payment_terms_days"):
        if given[name] is None:
            values[name] = getattr(quotation, name)
    return values
