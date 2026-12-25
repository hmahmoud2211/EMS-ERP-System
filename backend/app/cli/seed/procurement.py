"""The synthetic purchases (procurement_data), each step through the module's rules and done by whom
it belongs to: the asker, the purchasing officer, the approver, and the warehouse keeper."""

from datetime import timedelta
from decimal import Decimal
from functools import partial

from sqlalchemy import select

from app.cli.seed.procurement_data import (
    BENCH_ORDER,
    BENCH_PRICE,
    MANAGER,
    OFFICER,
    PANEL,
    PANEL_ORDER,
    QUOTED,
    REQUESTS,
    RFQ_TITLE,
    SUPPLIERS,
    WHY_NILE,
    WORKSHOP,
    Maker,
    Needed,
    Request,
)
from app.cli.seed.procurement_desk import access_of, order_desk
from app.cli.seed.procurement_receipts import seed_deliveries
from app.cli.seed.sales import approve
from app.cli.seed.seeding import Seeding
from app.cli.seed.stock_data import MAIN_STORE
from app.modules.inventory.models import UnitOfMeasure
from app.modules.procurement import permissions
from app.modules.procurement.enums import SupplierApproval
from app.modules.procurement.models import (
    PURCHASE_ORDER,
    PURCHASE_REQUEST,
    PurchaseOrder,
    PurchaseRequest,
    PurchaseRequestLine,
    Rfq,
    RfqLine,
    Supplier,
)
from app.modules.procurement.schemas.contacts import SupplierContactCreate
from app.modules.procurement.schemas.orders import (
    PurchaseOrderCreate,
    PurchaseOrderLineWrite,
    PurchaseOrderSend,
    PurchaseOrderSubmit,
)
from app.modules.procurement.schemas.quotations import (
    SupplierQuotationCreate,
    SupplierQuotationLineWrite,
)
from app.modules.procurement.schemas.requests import (
    PurchaseRequestCreate,
    PurchaseRequestLineWrite,
    PurchaseRequestSubmit,
)
from app.modules.procurement.schemas.rfqs import RfqCreate, RfqSelect, RfqSend, RfqSupplierWrite
from app.modules.procurement.schemas.suppliers import SupplierCreate
from app.modules.procurement.services.contacts import SupplierContactService
from app.modules.procurement.services.desk import SupplierDesk
from app.modules.procurement.services.order_approval import OrderApprovals
from app.modules.procurement.services.order_desk import OrderDesk
from app.modules.procurement.services.order_making import NewOrders
from app.modules.procurement.services.orders import PurchaseOrders
from app.modules.procurement.services.quotations import SupplierQuotations
from app.modules.procurement.services.request_approval import RequestApprovals
from app.modules.procurement.services.requests import PurchaseRequests
from app.modules.procurement.services.rfqs import Rfqs
from app.modules.procurement.services.selection import select_quotation
from app.modules.procurement.services.suppliers import SupplierService
from app.modules.sales.services.approval import today

CURRENCY = "EGP"


async def seed_procurement(seeding: Seeding) -> None:
    for maker in SUPPLIERS:
        make = partial(_supplier, seeding, maker)
        await seeding.ensure("suppliers", maker.name_en, Supplier, make, by="name_en")
    for request in REQUESTS:
        ask = partial(_request, seeding, request)
        await seeding.ensure("purchase requests", request.title, PurchaseRequest, ask, by="title")
    quote = partial(_quotations, seeding)
    await seeding.ensure("requests for quotation", RFQ_TITLE, Rfq, quote, by="title")
    for title, order in ((PANEL_ORDER, _panel_order), (BENCH_ORDER, _bench_order)):
        place = partial(order, seeding)
        await seeding.ensure("purchase orders", title, PurchaseOrder, place, by="title")
    await seed_deliveries(seeding)


async def _supplier(seeding: Seeding, maker: Maker) -> Supplier:
    def desk(who: str) -> SupplierDesk:
        return SupplierDesk(seeding.session, access_of(seeding, who, permissions.SUPPLIERS_MANAGE))

    supplier = await SupplierService(desk(OFFICER)).create(
        SupplierCreate(
            name_en=maker.name_en,
            name_ar=maker.name_ar,
            email=maker.email,
            country_code="EG",
            currency_code=CURRENCY,
            payment_terms_days=30,
        )
    )
    contact = SupplierContactCreate(name=maker.contact, email=maker.email, is_primary=True)
    await SupplierContactService(desk(OFFICER)).create(supplier.id, contact)
    if not maker.approved:
        return supplier
    note = "Synthetic: its references were checked."
    return await SupplierService(desk(MANAGER)).decide(
        supplier.id, SupplierApproval.APPROVED, supplier.version, note
    )


async def _request(seeding: Seeding, wanted: Request) -> PurchaseRequest:
    desk = order_desk(seeding, wanted.asked_by, permissions.REQUESTS_CREATE).requests
    request = await PurchaseRequests(desk).create(
        PurchaseRequestCreate(
            title=wanted.title,
            reason=wanted.reason,
            department_id=seeding.ids[wanted.department],
            needed_by=today() + timedelta(days=45),
            currency_code=CURRENCY,
            lines=[await _needed(seeding, line) for line in wanted.lines],
        )
    )
    submit = PurchaseRequestSubmit(version=request.version)
    request = await RequestApprovals(desk).submit(request.id, submit)
    if wanted.approved:
        await approve(seeding, PURCHASE_REQUEST, request.id)
    return request


async def _needed(seeding: Seeding, line: Needed) -> PurchaseRequestLineWrite:
    unit = None
    if line.unit is not None:
        statement = select(UnitOfMeasure.id).where(
            UnitOfMeasure.organization_id == seeding.organization_id,
            UnitOfMeasure.code == line.unit,
        )
        unit = (await seeding.session.execute(statement)).scalar_one()
    return PurchaseRequestLineWrite(
        product_id=seeding.ids[line.product] if line.product else None,
        description=line.description,
        unit_id=unit,
        quantity=Decimal(line.quantity),
    )


async def _quotations(seeding: Seeding) -> Rfq:
    """Asked of two suppliers, both of which answered, and the manager selected one."""
    desk = order_desk(seeding, OFFICER, permissions.RFQS_MANAGE).sourcing
    rfqs = Rfqs(desk)
    rfq = await rfqs.create(
        RfqCreate(
            purchase_request_id=seeding.ids[PANEL.title],
            title=RFQ_TITLE,
            respond_by=today() + timedelta(days=10),
            suppliers=[
                RfqSupplierWrite(supplier_id=seeding.ids[each.supplier.name_en]) for each in QUOTED
            ],
        )
    )
    rfq = await rfqs.send(rfq.id, RfqSend(version=rfq.version))
    rfq_id = rfq.id
    asked = (
        select(RfqLine.id)
        .join(PurchaseRequestLine, PurchaseRequestLine.id == RfqLine.purchase_request_line_id)
        .where(RfqLine.rfq_id == rfq_id)
        .order_by(PurchaseRequestLine.position)
    )
    lines = list((await seeding.session.execute(asked)).scalars())
    made = []
    for each in QUOTED:
        priced = zip(lines, each.prices, strict=True)
        payload = SupplierQuotationCreate(
            rfq_id=rfq_id,
            supplier_id=seeding.ids[each.supplier.name_en],
            reference=each.reference,
            received_on=today(),
            currency_code=CURRENCY,
            delivery_cost=Decimal(each.delivery),
            lead_time_days=each.lead_time_days,
            payment_terms_days=30,
            lines=[
                SupplierQuotationLineWrite(rfq_line_id=line, unit_price=Decimal(price))
                for line, price in priced
            ],
        )
        made.append((await SupplierQuotations(desk).create(payload)).id)
    manager = order_desk(seeding, MANAGER, permissions.QUOTATIONS_COMPARE).sourcing
    await seeding.session.refresh(rfq)
    choice = RfqSelect(version=rfq.version, quotation_id=made[0], reason=WHY_NILE)
    return await select_quotation(manager, rfq_id, choice)


async def _panel_order(seeding: Seeding) -> PurchaseOrder:
    """As it was quoted, approved by the officer's manager, and sent."""
    desk = order_desk(seeding, OFFICER, permissions.ORDERS_CREATE)
    created = await _place(
        desk,
        PurchaseOrderCreate(
            rfq_id=seeding.ids[RFQ_TITLE],
            title=PANEL_ORDER,
            warehouse_id=seeding.ids[MAIN_STORE],
            expected_on=today() + timedelta(days=14),
        ),
    )
    await approve(seeding, PURCHASE_ORDER, created.id)
    await seeding.session.refresh(created)
    send = PurchaseOrderSend(version=created.version)
    return await PurchaseOrders(desk).send(created.id, send)


async def _bench_order(seeding: Seeding) -> PurchaseOrder:
    """Without a quotation, waiting for the officer's manager."""
    statement = select(PurchaseRequestLine.id, PurchaseRequestLine.quantity).where(
        PurchaseRequestLine.purchase_request_id == seeding.ids[WORKSHOP.title]
    )
    [(line_id, quantity)] = await seeding.session.execute(statement)
    return await _place(
        order_desk(seeding, OFFICER, permissions.ORDERS_CREATE),
        PurchaseOrderCreate(
            purchase_request_id=seeding.ids[WORKSHOP.title],
            title=BENCH_ORDER,
            supplier_id=seeding.ids[SUPPLIERS[1].name_en],
            currency_code=CURRENCY,
            lines=[
                PurchaseOrderLineWrite(
                    request_line_id=line_id, quantity=quantity, unit_price=Decimal(BENCH_PRICE)
                )
            ],
        ),
    )


async def _place(desk: OrderDesk, payload: PurchaseOrderCreate) -> PurchaseOrder:
    order = await NewOrders(desk).create(payload)
    submit = PurchaseOrderSubmit(version=order.version)
    return await OrderApprovals(desk).submit(order.id, submit)
