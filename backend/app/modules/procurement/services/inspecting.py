"""Quality inspections (D-170, BUSINESS_WORKFLOWS B8): how much of a delivery is accepted, and how
much is rejected and goes back to the supplier with the same transaction."""

import uuid
from collections.abc import Mapping, Sequence

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.procurement import permissions
from app.modules.procurement.enums import ReturnReason
from app.modules.procurement.exceptions import ProcurementError, procurement_error
from app.modules.procurement.models import (
    GoodsReceipt,
    GoodsReceiptLine,
    QualityInspection,
    QualityInspectionLine,
)
from app.modules.procurement.schemas.receipts import InspectionLineWrite, QualityInspectionCreate
from app.modules.procurement.services.desk import invalid
from app.modules.procurement.services.receipt_desk import ReceiptDesk, check_day
from app.modules.procurement.services.sending_back import GoingBack, PurchaseReturns, WhyBack
from app.shared.services.records import found


async def inspect(
    desk: ReceiptDesk, receipt_id: uuid.UUID, payload: QualityInspectionCreate
) -> GoodsReceipt:
    check_day("inspected_on", payload.inspected_on)
    permission = permissions.INSPECTIONS_RECORD
    order, receipt = found(await desk.to_change(receipt_id, permission))
    if payload.inspected_on < receipt.received_on:
        raise invalid("inspected_on", FieldErrorCode.OUT_OF_RANGE)
    lines = await desk.lines_of(receipt_id)
    _check(payload.lines, lines)
    inspection = QualityInspection(
        id=uuid.uuid7(),
        organization_id=desk.organization_id,
        goods_receipt_id=receipt_id,
        inspected_on=payload.inspected_on,
        inspected_by_id=desk.user_id,
        note=payload.note,
    )
    desk.session.add(inspection)
    await desk.session.flush()
    desk.session.add_all(
        QualityInspectionLine(
            id=uuid.uuid7(),
            organization_id=desk.organization_id,
            quality_inspection_id=inspection.id,
            goods_receipt_line_id=each.receipt_line_id,
            accepted_quantity=each.accepted_quantity,
            rejected_quantity=each.rejected_quantity,
            finding=each.finding,
        )
        for each in payload.lines
    )
    rejected = [
        GoingBack(
            *(f"lines.{index}", "rejected_quantity", each.receipt_line_id),
            *(each.rejected_quantity, each.location_id, each.serial_numbers),
        )
        for index, each in enumerate(payload.lines)
        if each.rejected_quantity
    ]
    if rejected:
        why = WhyBack(
            *(payload.inspected_on, ReturnReason.REJECTED, payload.note, payload.warehouse_id),
            inspection.id,
        )
        await PurchaseReturns(desk).send_back(order, receipt, rejected, why, permission)
    # With what went back: a line rejects no more than that.
    for each in payload.lines:
        line = lines[each.receipt_line_id]
        line.accepted_quantity += each.accepted_quantity
        line.rejected_quantity += each.rejected_quantity
    await desk.session.commit()
    return receipt


def _check(
    written: Sequence[InspectionLineWrite], lines: Mapping[uuid.UUID, GoodsReceiptLine]
) -> None:
    details, over, seen = [], [], set[uuid.UUID]()
    for index, each in enumerate(written):
        field = f"lines.{index}"
        line = lines.get(each.receipt_line_id)
        if line is None or line.id in seen:
            code = FieldErrorCode.INVALID_REFERENCE if line is None else FieldErrorCode.NOT_UNIQUE
            details.append(field_detail(f"{field}.receipt_line_id", code))
            continue
        seen.add(line.id)
        inspected = each.accepted_quantity + each.rejected_quantity
        if not inspected:
            details.append(field_detail(f"{field}.accepted_quantity", FieldErrorCode.REQUIRED))
        if each.rejected_quantity and each.finding is None:
            details.append(field_detail(f"{field}.finding", FieldErrorCode.REQUIRED))
        if not each.rejected_quantity:
            details += [
                field_detail(f"{field}.{name}", FieldErrorCode.INVALID_CHOICE)
                for name in ("location_id", "serial_numbers")
                if getattr(each, name)
            ]
        left = line.quantity - line.accepted_quantity - line.rejected_quantity
        if inspected > left:
            name = "rejected_quantity" if each.rejected_quantity > left else "accepted_quantity"
            params = {"left": f"{left:f}"}
            over.append(field_detail(f"{field}.{name}", FieldErrorCode.OUT_OF_RANGE, params))
    if details:
        raise AppError(ErrorCode.VALIDATION_ERROR, details=details)
    if over:
        raise procurement_error(ProcurementError.EXCEEDS_RECEIPT, *over)
