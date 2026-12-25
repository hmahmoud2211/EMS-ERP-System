"""What came of the synthetic order (procurement_data), what its inspection found, and what its
supplier billed: one invoice matches, and the other waits for the finance manager."""

import uuid
from decimal import Decimal
from functools import partial
from typing import Any

from sqlalchemy import select

from app.cli.seed.procurement_data import (
    BROKEN_FAN,
    CAME_FANS,
    CAME_PLC,
    DELIVERED,
    DELIVERY_NOTE,
    ENGINEER,
    EXCEPTION,
    LEAD,
    MATCHED,
    OFFICER,
    PANEL_ORDER,
    PLC,
    QUOTED,
    WRONG_PRICE,
)
from app.cli.seed.procurement_desk import order_desk
from app.cli.seed.seeding import Seeding
from app.cli.seed.stock_data import FAN, MAIN_STORE
from app.modules.inventory.models import StorageLocation
from app.modules.procurement import permissions
from app.modules.procurement.enums import ChargeKind
from app.modules.procurement.models import (
    GoodsReceipt,
    GoodsReceiptLine,
    PurchaseOrderLine,
    PurchaseRequestLine,
    SupplierInvoice,
)
from app.modules.procurement.schemas.invoices import (
    InvoicedChargeWrite,
    InvoicedGoodsWrite,
    SupplierInvoiceCreate,
)
from app.modules.procurement.schemas.receipts import (
    GoodsReceiptCreate,
    GoodsReceiptLineWrite,
    InspectionLineWrite,
    QualityInspectionCreate,
)
from app.modules.procurement.services.inspecting import inspect
from app.modules.procurement.services.invoice_desk import InvoiceDesk
from app.modules.procurement.services.invoicing import SupplierInvoicing
from app.modules.procurement.services.receipt_desk import ReceiptDesk
from app.modules.procurement.services.receiving import GoodsReceiving
from app.modules.sales.services.approval import today

FANS_PRICE, PLC_PRICE = (Decimal(price) for price in QUOTED[0].prices)
FREIGHT = Decimal(QUOTED[0].delivery)


async def seed_deliveries(seeding: Seeding) -> None:
    receive = partial(_receive, seeding)
    by = "delivery_note"
    await seeding.ensure("goods receipts", DELIVERY_NOTE, GoodsReceipt, receive, by=by)
    lines = await _ordered(seeding)
    kept = Decimal(CAME_FANS - 1)
    goods = InvoicedGoodsWrite(order_line_id=lines[FAN], quantity=kept, unit_price=FANS_PRICE)
    freight = InvoicedChargeWrite(kind=ChargeKind.DELIVERY, amount=FREIGHT)
    await _invoice(seeding, MATCHED, goods, kept * FANS_PRICE + FREIGHT, [freight])
    price = Decimal(WRONG_PRICE)
    both = InvoicedGoodsWrite(order_line_id=lines[PLC], quantity=Decimal(2), unit_price=price)
    await _invoice(seeding, EXCEPTION, both, 2 * price, [])


async def _ordered(seeding: Seeding) -> dict[str, uuid.UUID]:
    """The order's lines, by the names of their products."""
    statement = (
        select(PurchaseRequestLine.product_id, PurchaseOrderLine.id)
        .join(
            PurchaseRequestLine,
            PurchaseRequestLine.id == PurchaseOrderLine.purchase_request_line_id,
        )
        .where(PurchaseOrderLine.purchase_order_id == seeding.ids[PANEL_ORDER])
    )
    found = {row.product_id: row.id for row in await seeding.session.execute(statement)}
    return {name: found[seeding.ids[name]] for name in (FAN, PLC)}


async def _bin(seeding: Seeding, code: str) -> uuid.UUID:
    statement = select(StorageLocation.id).where(
        StorageLocation.warehouse_id == seeding.ids[MAIN_STORE], StorageLocation.code == code
    )
    found: uuid.UUID = (await seeding.session.execute(statement)).scalar_one()
    return found


async def _receive(seeding: Seeding) -> GoodsReceipt:
    """Received by the keeper, then inspected by the warehouse manager: the broken fan goes back."""
    lines = await _ordered(seeding)
    shelf = await _bin(seeding, "SYN-A2")
    keeper = ReceiptDesk(order_desk(seeding, LEAD, permissions.RECEIPTS_CREATE))
    receipt = await GoodsReceiving(keeper).create(
        GoodsReceiptCreate(
            purchase_order_id=seeding.ids[PANEL_ORDER],
            received_on=today(),
            delivery_note=DELIVERY_NOTE,
            note=DELIVERED,
            lines=[
                GoodsReceiptLineWrite(
                    order_line_id=lines[FAN], quantity=Decimal(CAME_FANS), location_id=shelf
                ),
                GoodsReceiptLineWrite(
                    order_line_id=lines[PLC],
                    quantity=Decimal(1),
                    location_id=await _bin(seeding, "SYN-A1"),
                    serial_numbers=[CAME_PLC],
                ),
            ],
        )
    )
    statement = select(GoodsReceiptLine.id).where(
        GoodsReceiptLine.goods_receipt_id == receipt.id,
        GoodsReceiptLine.purchase_order_line_id == lines[FAN],
    )
    fans = (await seeding.session.execute(statement)).scalar_one()
    manager = ReceiptDesk(order_desk(seeding, ENGINEER, permissions.INSPECTIONS_RECORD))
    found = InspectionLineWrite(
        receipt_line_id=fans,
        accepted_quantity=Decimal(CAME_FANS - 1),
        rejected_quantity=Decimal(1),
        finding=BROKEN_FAN,
        location_id=shelf,
    )
    inspection = QualityInspectionCreate(inspected_on=today(), note=BROKEN_FAN, lines=[found])
    return await inspect(manager, receipt.id, inspection)


async def _invoice(
    seeding: Seeding,
    number: str,
    goods: InvoicedGoodsWrite,
    total: Decimal,
    charges: list[InvoicedChargeWrite],
) -> None:
    desk = InvoiceDesk(
        ReceiptDesk(order_desk(seeding, OFFICER, permissions.SUPPLIER_INVOICES_MANAGE))
    )
    payload = SupplierInvoiceCreate(
        supplier_invoice_no=number,
        purchase_order_id=seeding.ids[PANEL_ORDER],
        invoice_date=today(),
        currency_code="EGP",
        lines=[goods],
        charges=charges,
        tax_total=Decimal(0),
        total=total,
    )
    enter: Any = partial(SupplierInvoicing(desk).create, payload)
    by = "supplier_invoice_no"
    await seeding.ensure("suppliers' invoices", number, SupplierInvoice, enter, by=by)
