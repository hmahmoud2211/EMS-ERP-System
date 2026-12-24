"""Races, with real commits on separate connections (D-166 to D-171).

These tests commit for real, so they delete what they create. The audit trail stays: it is
append-only.
"""

import asyncio
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.permissions import AccessContext, Grant
from app.core.security import Principal
from app.main import build_registry
from app.modules.access.tests.factories import AccessFactories
from app.modules.approvals.tests.support import Staff, approvals_of
from app.modules.procurement.enums import ReturnReason, SpreadBasis
from app.modules.procurement.models import (
    GoodsReceipt,
    GoodsReceiptLine,
    PurchaseOrder,
    PurchaseRequest,
    Rfq,
    SupplierBankAccount,
    SupplierPrice,
    SupplierQuotation,
)
from app.modules.procurement.permissions import SUPPLIERS_MANAGE
from app.modules.procurement.schemas.invoices import ChargesSpread, SupplierInvoiceCreate
from app.modules.procurement.schemas.orders import PurchaseOrderCreate, PurchaseOrderLineWrite
from app.modules.procurement.schemas.prices import SupplierPriceCreate
from app.modules.procurement.schemas.quotations import (
    SupplierQuotationCreate,
    SupplierQuotationLineWrite,
)
from app.modules.procurement.schemas.receipts import (
    GoodsReceiptCreate,
    GoodsReceiptLineWrite,
    PurchaseReturnCreate,
    PurchaseReturnLineWrite,
)
from app.modules.procurement.schemas.requests import PurchaseRequestSubmit
from app.modules.procurement.schemas.rfqs import RfqSelect
from app.modules.procurement.schemas.suppliers import SupplierCreate
from app.modules.procurement.services.bank_accounts import SupplierBankAccountService
from app.modules.procurement.services.desk import SupplierDesk
from app.modules.procurement.services.invoice_desk import InvoiceDesk
from app.modules.procurement.services.invoicing import SupplierInvoicing
from app.modules.procurement.services.order_desk import OrderDesk
from app.modules.procurement.services.order_making import NewOrders
from app.modules.procurement.services.prices import PriceService
from app.modules.procurement.services.quotations import SupplierQuotations
from app.modules.procurement.services.receipt_desk import ReceiptDesk
from app.modules.procurement.services.receiving import GoodsReceiving
from app.modules.procurement.services.request_approval import RequestApprovals
from app.modules.procurement.services.request_desk import RequestDesk
from app.modules.procurement.services.rfq_desk import RfqDesk
from app.modules.procurement.services.selection import select_quotation
from app.modules.procurement.services.sending_back import PurchaseReturns
from app.modules.procurement.services.spreading import spread
from app.modules.procurement.services.suppliers import SupplierService
from app.modules.procurement.tests.support import MODULES, PurchasingOffice
from app.shared.schemas.second_person import ApproveRequest, RejectRequest
from app.shared.services.encryption import secret_box_for
from app.shared.services.scope import DataScope
from tests.support.access import GrantTable
from tests.support.purge import purge

type Work = Callable[[AsyncSession, AccessContext], Awaitable[object]]


@dataclass(frozen=True)
class Race:
    sessions: async_sessionmaker[AsyncSession]
    organization_id: uuid.UUID
    user_id: uuid.UUID
    supplier_id: uuid.UUID
    product_id: uuid.UUID
    account_id: uuid.UUID
    request_id: uuid.UUID
    rfq_id: uuid.UUID
    rfq_line_id: uuid.UUID
    quotation_id: uuid.UUID
    quoting_id: uuid.UUID
    wanted_id: uuid.UUID
    wanted_line_id: uuid.UUID
    sent_id: uuid.UUID
    sent_line_id: uuid.UUID
    receipt_id: uuid.UUID
    receipt_line_id: uuid.UUID
    invoice_id: uuid.UUID

    async def both(self, *work: Work) -> list[str]:
        """The outcome of each of those who work at once: an error code, or `done`."""

        async def everything(permission: str) -> Grant:
            return Grant(permission, DataScope.ORGANIZATION)

        grant = Grant(SUPPLIERS_MANAGE, DataScope.ORGANIZATION)
        access = AccessContext(Principal(self.user_id), self.organization_id, grant, everything)

        async def attempt(one: Work) -> str:
            async with self.sessions() as session:
                try:
                    await one(session, access)
                except AppError as error:
                    return str(error.code)
                return "done"

        return sorted(await asyncio.gather(*(attempt(one) for one in work)))


@pytest.fixture
async def race(db_engine: AsyncEngine) -> AsyncIterator[Race]:
    sessions = async_sessionmaker(db_engine, expire_on_commit=False, autoflush=False)
    factories = AccessFactories()
    async with sessions() as setup:
        org = await factories.organization_with_access(setup)
        office = PurchasingOffice(setup, Staff(setup, factories, org), GrantTable())
        asker, decider = await office.person(), await office.person()
        supplier_id, product_id = await office.supplier(), await office.product()
        account_id = await office.account(supplier_id, asker.user_id)
        request_id = await office.request(asker.user_id)
        await office.approved_by(decider, asker)
        wanted_id = await office.request(asker.user_id, status="approved")
        quoted_id, quoting_id = await office.supplier(), await office.supplier()
        rfq_id = await office.rfq(wanted_id, quoted_id, quoting_id)
        [rfq_line_id] = await office.rfq_line_ids(rfq_id)
        quotation_id = await office.quotation(rfq_id, quoted_id, "10")
        [wanted_line_id] = await office.request_line_ids(wanted_id)
        bought_id = await office.request(asker.user_id, (5,), status="approved")
        sent_id = await office.order(
            *(bought_id, supplier_id, asker.user_id, (5, "10")),
            status="sent",
            approved_by_id=decider.user_id,
        )
        [sent_line_id] = await office.order_line_ids(sent_id)
        receipt_id = await office.goods_receipt(sent_id, asker.user_id, 2)
        came = select(GoodsReceiptLine.id).where(GoodsReceiptLine.goods_receipt_id == receipt_id)
        receipt_line_id = (await setup.execute(came)).scalar_one()
        invoice_id = await office.invoice(supplier_id, asker.user_id, status="matched")
    try:
        yield Race(
            *(sessions, org.organization_id, decider.user_id),
            *(supplier_id, product_id, account_id, request_id),
            *(rfq_id, rfq_line_id, quotation_id, quoting_id),
            *(wanted_id, wanted_line_id),
            *(sent_id, sent_line_id, receipt_id, receipt_line_id, invoice_id),
        )
    finally:
        await purge(sessions, org.organization_id, [org.user_id, asker.user_id, decider.user_id])


async def test_two_who_add_the_same_supplier_at_once_add_it_once(race: Race) -> None:
    payload = SupplierCreate(name_en="Synthetic twin")

    async def add(session: AsyncSession, access: AccessContext) -> None:
        await SupplierService(SupplierDesk(session, access)).create(payload)

    assert await race.both(add, add) == ["done", "procurement.supplier_exists"]


async def test_two_prices_for_the_same_days_leave_one(race: Race) -> None:
    payload = SupplierPriceCreate(
        supplier_id=race.supplier_id,
        product_id=race.product_id,
        unit_price=Decimal(5),
        currency_code="EGP",
        valid_from=date(2026, 1, 1),
    )

    async def add(session: AsyncSession, access: AccessContext) -> None:
        await PriceService(SupplierDesk(session, access)).create(payload)

    assert await race.both(add, add) == ["done", "procurement.price_overlaps"]
    async with race.sessions() as session:
        count = select(func.count()).where(SupplierPrice.supplier_id == race.supplier_id)
        assert (await session.execute(count)).scalar_one() == 1


async def test_a_bank_account_is_decided_on_once(race: Race) -> None:
    box = secret_box_for(get_settings())

    async def approve(session: AsyncSession, access: AccessContext) -> None:
        service = SupplierBankAccountService(session, access, box)
        await service.approve(race.account_id, ApproveRequest(version=1))

    async def reject(session: AsyncSession, access: AccessContext) -> None:
        service = SupplierBankAccountService(session, access, box)
        await service.reject(race.account_id, RejectRequest(version=1, note="Synthetic"))

    assert await race.both(approve, reject) == ["done", "version_conflict"]
    async with race.sessions() as session:
        account = await session.get_one(SupplierBankAccount, race.account_id)
        assert account.status in {"approved", "rejected"}
        assert account.version == 2


async def test_a_purchase_request_sent_twice_at_once_has_one_approval(race: Race) -> None:
    registry = build_registry(MODULES)

    async def submit(session: AsyncSession, access: AccessContext) -> None:
        desk = RequestDesk(session, registry, access)
        await RequestApprovals(desk).submit(race.request_id, PurchaseRequestSubmit(version=1))

    assert await race.both(submit, submit) == ["done", "version_conflict"]
    async with race.sessions() as session:
        assert len(await approvals_of(session, race.request_id)) == 1
        assert (await session.get_one(PurchaseRequest, race.request_id)).status == "in_review"


async def test_a_suppliers_quotation_is_written_down_once(race: Race) -> None:
    registry = build_registry(MODULES)

    async def write(session: AsyncSession, access: AccessContext) -> None:
        desk = RfqDesk(RequestDesk(session, registry, access))
        await SupplierQuotations(desk).create(_quoted(race))

    assert await race.both(write, write) == ["done", "procurement.quotation_exists"]


async def test_nothing_is_selected_from_a_comparison_that_changes_meanwhile(race: Race) -> None:
    """Whichever comes first, the other is refused."""
    registry = build_registry(MODULES)

    async def write(session: AsyncSession, access: AccessContext) -> None:
        desk = RfqDesk(RequestDesk(session, registry, access))
        await SupplierQuotations(desk).create(_quoted(race))

    async def choose(session: AsyncSession, access: AccessContext) -> None:
        desk = RfqDesk(RequestDesk(session, registry, access))
        choice = RfqSelect(version=1, quotation_id=race.quotation_id, reason="Synthetic")
        await select_quotation(desk, race.rfq_id, choice)

    outcome = await race.both(write, choose)
    async with race.sessions() as session:
        status = (await session.get_one(Rfq, race.rfq_id)).status
        count = select(func.count()).where(SupplierQuotation.rfq_id == race.rfq_id)
        quotations = (await session.execute(count)).scalar_one()
    assert (outcome, status, quotations) in (
        (["done", "version_conflict"], "sent", 2),
        (["done", "procurement.rfq_locked"], "closed", 1),
    )


async def test_two_orders_for_the_same_goods_leave_one(race: Race) -> None:
    """Each has more than half of what was approved."""
    registry = build_registry(MODULES)
    line = PurchaseOrderLineWrite(
        request_line_id=race.wanted_line_id, quantity=Decimal(2), unit_price=Decimal(5)
    )
    payload = PurchaseOrderCreate(
        purchase_request_id=race.wanted_id,
        supplier_id=race.supplier_id,
        currency_code="EGP",
        lines=[line],
    )

    async def order(session: AsyncSession, access: AccessContext) -> None:
        desk = OrderDesk(RfqDesk(RequestDesk(session, registry, access)))
        await NewOrders(desk).create(payload)

    assert await race.both(order, order) == ["done", "procurement.quantity_exceeded"]
    async with race.sessions() as session:
        count = select(func.count()).where(PurchaseOrder.purchase_request_id == race.wanted_id)
        assert (await session.execute(count)).scalar_one() == 1


async def test_two_deliveries_of_the_same_goods_leave_one(race: Race) -> None:
    """Each has more than half of what still was to come."""
    registry = build_registry(MODULES)
    line = GoodsReceiptLineWrite(order_line_id=race.sent_line_id, quantity=Decimal(2))
    payload = GoodsReceiptCreate(
        purchase_order_id=race.sent_id, received_on=date(2026, 1, 5), lines=[line]
    )

    async def receive(session: AsyncSession, access: AccessContext) -> None:
        orders = OrderDesk(RfqDesk(RequestDesk(session, registry, access)))
        await GoodsReceiving(ReceiptDesk(orders)).create(payload)

    assert await race.both(receive, receive) == ["done", "procurement.exceeds_order"]
    async with race.sessions() as session:
        count = select(func.count()).where(GoodsReceipt.purchase_order_id == race.sent_id)
        assert (await session.execute(count)).scalar_one() == 2
        order = await session.get_one(PurchaseOrder, race.sent_id)
        assert (order.status, order.committed_total) == ("partially_received", Decimal(10))


async def test_the_same_goods_go_back_once(race: Race) -> None:
    registry = build_registry(MODULES)
    line = PurchaseReturnLineWrite(receipt_line_id=race.receipt_line_id, quantity=Decimal(2))
    payload = PurchaseReturnCreate(
        goods_receipt_id=race.receipt_id,
        returned_on=date(2026, 1, 5),
        reason=ReturnReason.DAMAGED,
        lines=[line],
    )

    async def send_back(session: AsyncSession, access: AccessContext) -> None:
        orders = OrderDesk(RfqDesk(RequestDesk(session, registry, access)))
        await PurchaseReturns(ReceiptDesk(orders)).create(payload)

    assert await race.both(send_back, send_back) == ["done", "procurement.exceeds_receipt"]


async def test_a_suppliers_invoice_is_entered_once(race: Race) -> None:
    """Two spellings of one number, for an order and for charges alone, which lock nothing in
    common."""
    registry = build_registry(MODULES)
    common: dict[str, Any] = {"invoice_date": date(2026, 1, 5), "currency_code": "EGP"}
    common |= {"tax_total": "0", "total": "10"}
    line = {"order_line_id": race.sent_line_id, "quantity": "1", "unit_price": "10"}
    for_order = {"purchase_order_id": race.sent_id, "lines": [line]}
    alone = {"supplier_id": race.supplier_id, "charges": [{"kind": "customs", "amount": "10"}]}

    def entering(number: str, values: dict[str, Any]) -> Work:
        payload = SupplierInvoiceCreate.model_validate(
            common | {"supplier_invoice_no": number} | values
        )

        async def enter(session: AsyncSession, access: AccessContext) -> None:
            orders = OrderDesk(RfqDesk(RequestDesk(session, registry, access)))
            await SupplierInvoicing(InvoiceDesk(ReceiptDesk(orders))).create(payload)

        return enter

    outcome = await race.both(entering("Inv 7/26", for_order), entering("INV7/26", alone))
    assert outcome == ["done", "duplicate_record"]


async def test_charges_are_spread_once(race: Race) -> None:
    registry = build_registry(MODULES)
    payload = ChargesSpread(
        version=1, goods_receipt_ids=[race.receipt_id], basis=SpreadBasis.QUANTITY
    )

    async def share(session: AsyncSession, access: AccessContext) -> None:
        orders = OrderDesk(RfqDesk(RequestDesk(session, registry, access)))
        await spread(InvoiceDesk(ReceiptDesk(orders)), race.invoice_id, payload)

    assert await race.both(share, share) == ["done", "version_conflict"]


def _quoted(race: Race) -> SupplierQuotationCreate:
    line = SupplierQuotationLineWrite(rfq_line_id=race.rfq_line_id, unit_price=Decimal(9))
    return SupplierQuotationCreate(
        rfq_id=race.rfq_id,
        supplier_id=race.quoting_id,
        received_on=date(2026, 1, 5),
        currency_code="EGP",
        lines=[line],
    )
