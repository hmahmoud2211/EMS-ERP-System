"""Test support for the procurement module: one organization's purchasing, with records made
directly (D-166), as the services would leave them. Everything is synthetic, and the IBANs are of
banks that don't exist."""

import uuid
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any, Final

import httpx
from sqlalchemy import select

from app.core.config import get_settings
from app.modules.approvals.tests.requests import request_type
from app.modules.approvals.tests.support import (
    Person,
    latest_task,
    published_workflow,
    user_step,
)
from app.modules.employees.tests.profiles import IBAN
from app.modules.finance.interface import PartnerKind, SourceRef, keep_partner
from app.modules.inventory.tests.support import Stockroom
from app.modules.procurement.enums import MatchProblem
from app.modules.procurement.models import (
    PURCHASE_REQUEST,
    SUPPLIER,
    GoodsReceipt,
    GoodsReceiptLine,
    LandedCost,
    LandedCostLine,
    PurchaseOrder,
    PurchaseOrderLine,
    PurchaseRequest,
    PurchaseRequestLine,
    Rfq,
    RfqLine,
    RfqSupplier,
    Supplier,
    SupplierBankAccount,
    SupplierCategory,
    SupplierContact,
    SupplierEvaluation,
    SupplierInvoice,
    SupplierInvoiceLine,
    SupplierPrice,
    SupplierQuotation,
    SupplierQuotationLine,
    SupplierSelection,
)
from app.modules.procurement.permissions import PERMISSIONS
from app.modules.procurement.services.matching import Problem
from app.modules.procurement.services.sealed import ACCOUNT_NUMBER
from app.shared.registries import ModuleRegistry
from app.shared.services.configuration import FeatureFlagDefinition
from app.shared.services.encryption import secret_box_for
from tests.support.access import Caller

MODULES: Final = (
    *("users", "organizations", "employees", "access", "settings", "approvals"),
    *("notifications", "documents", "search", "finance", "inventory", "procurement"),
)
ALL_PERMISSIONS: Final = tuple(definition.code for definition in PERMISSIONS)
SUPPLIERS: Final = "/api/v1/suppliers"
CATEGORIES: Final = "/api/v1/supplier-categories"
PRICES: Final = "/api/v1/supplier-prices"
ACCOUNTS: Final = "/api/v1/supplier-bank-accounts"
REQUESTS: Final = "/api/v1/purchase-requests"
RFQS: Final = "/api/v1/rfqs"
QUOTATIONS: Final = "/api/v1/supplier-quotations"
ORDERS: Final = "/api/v1/purchase-orders"
RECEIPTS: Final = "/api/v1/goods-receipts"
RETURNS: Final = "/api/v1/purchase-returns"
INVOICES: Final = "/api/v1/supplier-invoices"
MATCHING: Final = "/api/v1/procurement-settings"
TASKS: Final = "/api/v1/approval-tasks"
TASKS_ACT: Final = "approvals.tasks.act"
START: Final = date(2026, 1, 1)
DETAILS: Final = {
    "bank_name": "Synthetic Bank",
    "holder_name": "Synthetic Supplies",
    "number_type": "iban",
}


def switched_on(registry: ModuleRegistry) -> None:
    """The module's flag, and that of the stock it buys, start off until Phase 6 passes its gate."""
    for key in ("module.procurement", "module.inventory"):
        registry.feature_flags[key] = FeatureFlagDefinition(key, default=True)


class PurchasingOffice(Stockroom):
    """The stockroom has the products that suppliers sell."""

    async def supplier_category(self, **values: Any) -> uuid.UUID:
        return await self.add(SupplierCategory(**self.ids(), **self._entry(values)))

    async def supplier(self, **values: Any) -> uuid.UUID:
        number = self.next()
        defaults = {
            "number": f"SUP-TEST-{number:03d}",
            "name_en": f"Synthetic supplier {number:03d}",
        }
        ids, record = self.ids(), defaults | values
        partner_id = await keep_partner(
            self.session,
            self.organization_id,
            PartnerKind.SUPPLIER,
            SourceRef(SUPPLIER, ids["id"]),
            name_en=record["name_en"],
            name_ar=record.get("name_ar"),
            is_active=record.get("status", "active") == "active",
        )
        return await self.add(Supplier(**ids, finance_partner_id=partner_id, **record))

    async def approved_supplier(self, **values: Any) -> uuid.UUID:
        """One on the approved list."""
        decided = {
            "approval_status": "approved",
            "approval_decided_at": datetime.now(UTC),
            "approval_decided_by_id": (await self.person()).user_id,
        }
        return await self.supplier(**(decided | values))

    async def contact(self, supplier_id: uuid.UUID, **values: Any) -> uuid.UUID:
        record = {"name": f"Synthetic contact {self.next():03d}"} | values
        return await self.add(SupplierContact(**self.ids(), supplier_id=supplier_id, **record))

    async def evaluation(self, supplier_id: uuid.UUID, **values: Any) -> uuid.UUID:
        scores = {"quality": 4, "delivery": 3, "price": 5, "service": 4}
        record = {"evaluated_on": START} | scores | values
        return await self.add(SupplierEvaluation(**self.ids(), supplier_id=supplier_id, **record))

    async def price(self, supplier_id: uuid.UUID, **values: Any) -> uuid.UUID:
        record = {"unit_price": "10", "currency_code": "EGP", "valid_from": START} | values
        if "product_id" not in record:
            record["product_id"] = await self.product()
        return await self.add(SupplierPrice(**self.ids(), supplier_id=supplier_id, **record))

    async def account(
        self, supplier_id: uuid.UUID, asked_by: uuid.UUID, **values: Any
    ) -> uuid.UUID:
        """One that waits, or that `approved_by` said yes to."""
        ids = self.ids()
        approved_by = values.pop("approved_by", None)
        if approved_by is not None:
            values |= {"decided_by_id": approved_by, "decided_at": datetime.now(UTC)}
            values |= {"status": "approved"} | values
        sealed = ACCOUNT_NUMBER.seal(secret_box_for(get_settings()), ids["id"], IBAN)
        record = DETAILS | {"number_sealed": sealed, "number_ending": IBAN[-4:]} | values
        return await self.add(
            SupplierBankAccount(**ids, supplier_id=supplier_id, requested_by_id=asked_by, **record)
        )

    async def request(
        self,
        asked_by: uuid.UUID,
        quantities: tuple[int, ...] = (3,),
        products: tuple[uuid.UUID, ...] = (),
        **values: Any,
    ) -> uuid.UUID:
        """A draft for the organization's first department, with a line for each of the
        `quantities`: of the product in the same place of `products`, or only described. Another
        `status` comes with the times that go with it."""
        now, status = datetime.now(UTC), values.get("status", "draft")
        if not {"department_id", "warehouse_id", "source_id"} & values.keys():
            values["department_id"] = self.staff.records.department_id
        if status != "draft":
            values |= {"submitted_at": now, "budget_check": "not_checked"}
        if status in {"approved", "cancelled"}:
            values["approved_at"] = now
        number = self.next()
        defaults = {
            "number": f"PR-TEST-{number:03d}",
            "title": f"Synthetic request {number:03d}",
            "currency_code": "EGP",
        }
        ids = self.ids()
        await self.add(PurchaseRequest(**ids, requested_by_id=asked_by, **(defaults | values)))
        unit_id = await self.unit()
        for position, quantity in enumerate(quantities, start=1):
            product_id = products[position - 1] if position <= len(products) else None
            await self.add(
                PurchaseRequestLine(
                    **self.ids(),
                    purchase_request_id=ids["id"],
                    position=position,
                    product_id=product_id,
                    description=None if product_id else "Synthetic cable trays",
                    unit_id=await self.unit_of(product_id) if product_id else unit_id,
                    quantity=quantity,
                )
            )
        return ids["id"]

    async def rfq(
        self, request_id: uuid.UUID, *supplier_ids: uuid.UUID, **values: Any
    ) -> uuid.UUID:
        """One that was sent to the suppliers, for every line. Another `status` comes with the
        times that go with it."""
        now, number = datetime.now(UTC), self.next()
        defaults: dict[str, Any] = {
            "number": f"RFQ-TEST-{number:03d}",
            "title": f"Synthetic request for quotation {number:03d}",
            "status": "sent",
            "sent_at": now,
        }
        if values.get("status") == "draft":
            defaults["sent_at"] = None
        rfq = Rfq(**self.ids(), purchase_request_id=request_id, **(defaults | values))
        rfq_id = await self.add(rfq)
        lines = select(PurchaseRequestLine.id).where(
            PurchaseRequestLine.purchase_request_id == request_id
        )
        for line_id in (await self.session.execute(lines)).scalars().all():
            await self.add(RfqLine(**self.ids(), rfq_id=rfq_id, purchase_request_line_id=line_id))
        for supplier_id in supplier_ids:
            await self.add(RfqSupplier(**self.ids(), rfq_id=rfq_id, supplier_id=supplier_id))
        return rfq_id

    async def rfq_line_ids(self, rfq_id: uuid.UUID) -> list[uuid.UUID]:
        """In the purchase request's order."""
        statement = (
            select(RfqLine.id)
            .join(PurchaseRequestLine, PurchaseRequestLine.id == RfqLine.purchase_request_line_id)
            .where(RfqLine.rfq_id == rfq_id)
            .order_by(PurchaseRequestLine.position)
        )
        return list((await self.session.execute(statement)).scalars())

    async def quotation(
        self, rfq_id: uuid.UUID, supplier_id: uuid.UUID, *prices: str | None, **values: Any
    ) -> uuid.UUID:
        """With a price for each line in its order, or None for one that isn't quoted."""
        quantities = select(RfqLine.id, PurchaseRequestLine.quantity).join(
            PurchaseRequestLine, PurchaseRequestLine.id == RfqLine.purchase_request_line_id
        )
        rows = await self.session.execute(
            quantities.where(RfqLine.rfq_id == rfq_id).order_by(PurchaseRequestLine.position)
        )
        quoted = [
            (row[0], row[1], Decimal(price))
            for row, price in zip(rows.all(), prices, strict=True)
            if price is not None
        ]
        record: dict[str, Any] = {"received_on": START, "currency_code": "EGP"}
        record["delivery_cost"] = Decimal(0)
        record |= values
        lines_total = sum((quantity * price for _, quantity, price in quoted), Decimal(0))
        ids = self.ids()
        await self.add(
            SupplierQuotation(
                **ids,
                rfq_id=rfq_id,
                supplier_id=supplier_id,
                lines_total=lines_total,
                total=lines_total + record["delivery_cost"],
                **record,
            )
        )
        for line_id, _, price in quoted:
            await self.add(
                SupplierQuotationLine(
                    **self.ids(), quotation_id=ids["id"], rfq_line_id=line_id, unit_price=price
                )
            )
        return ids["id"]

    async def selection(
        self, rfq_id: uuid.UUID, quotation_id: uuid.UUID, by: uuid.UUID
    ) -> uuid.UUID:
        """The quotation is selected, and the request for quotation closed."""
        now = datetime.now(UTC)
        rfq = await self.reload(Rfq, rfq_id)
        rfq.status, rfq.closed_at = "closed", now
        return await self.add(
            SupplierSelection(
                **self.ids(),
                rfq_id=rfq_id,
                quotation_id=quotation_id,
                selected_by_id=by,
                selected_at=now,
                reason="Synthetic",
            )
        )

    async def request_line_ids(self, request_id: uuid.UUID) -> list[uuid.UUID]:
        statement = (
            select(PurchaseRequestLine.id)
            .where(PurchaseRequestLine.purchase_request_id == request_id)
            .order_by(PurchaseRequestLine.position)
        )
        return list((await self.session.execute(statement)).scalars())

    async def order(
        self,
        request_id: uuid.UUID,
        supplier_id: uuid.UUID,
        made_by: uuid.UUID,
        *ordered: tuple[int, str],
        **values: Any,
    ) -> uuid.UUID:
        """A quantity and a price for each of the first lines of the purchase request. An approved
        or sent one names who approved it (`approved_by_id`)."""
        now, number = datetime.now(UTC), self.next()
        lines_total = sum((quantity * Decimal(price) for quantity, price in ordered), Decimal(0))
        record: dict[str, Any] = {
            "number": f"PO-TEST-{number:03d}",
            "title": f"Synthetic order {number:03d}",
            "currency_code": "EGP",
            "delivery_cost": Decimal(0),
        } | values
        total = lines_total + record["delivery_cost"]
        if record.get("status") in {"approved", "sent"}:
            record = {"submitted_at": now, "approved_at": now, "committed_total": total} | record
        if record.get("status") == "sent":
            record = {"sent_at": now} | record
        ids = self.ids()
        await self.add(
            PurchaseOrder(
                **ids,
                purchase_request_id=request_id,
                supplier_id=supplier_id,
                made_by_id=made_by,
                lines_total=lines_total,
                total=total,
                **record,
            )
        )
        line_ids = await self.request_line_ids(request_id)
        for line_id, (quantity, price) in zip(line_ids, ordered, strict=False):
            await self.add(
                PurchaseOrderLine(
                    **self.ids(),
                    purchase_order_id=ids["id"],
                    purchase_request_line_id=line_id,
                    quantity=quantity,
                    unit_price=price,
                )
            )
        return ids["id"]

    async def order_line_ids(self, order_id: uuid.UUID) -> list[uuid.UUID]:
        """In the purchase request's order."""
        statement = (
            select(PurchaseOrderLine.id)
            .join(
                PurchaseRequestLine,
                PurchaseRequestLine.id == PurchaseOrderLine.purchase_request_line_id,
            )
            .where(PurchaseOrderLine.purchase_order_id == order_id)
            .order_by(PurchaseRequestLine.position)
        )
        return list((await self.session.execute(statement)).scalars())

    async def goods_receipt(
        self, order_id: uuid.UUID, by: uuid.UUID, quantity: int = 1, **values: Any
    ) -> uuid.UUID:
        """Some of the first line of a sent order, whose other lines or the rest still are to come.
        Nothing of it is kept in stock."""
        order = await self.reload(PurchaseOrder, order_id)
        line = await self.reload(PurchaseOrderLine, (await self.order_line_ids(order_id))[0])
        order.status = "partially_received"
        order.committed_total = order.total - quantity * line.unit_price
        line.received_quantity += quantity
        ids = self.ids()
        record = {
            "number": f"GRN-TEST-{self.next():03d}",
            "received_on": START,
            "exchange_rate": 1,
        } | values
        cost, line_id = line.unit_price, line.id
        await self.add(GoodsReceipt(**ids, purchase_order_id=order_id, received_by_id=by, **record))
        await self.add(
            GoodsReceiptLine(
                **self.ids(),
                goods_receipt_id=ids["id"],
                position=1,
                purchase_order_line_id=line_id,
                quantity=quantity,
                unit_cost=cost,
            )
        )
        return ids["id"]

    async def finish(self, order_id: uuid.UUID, status: str) -> None:
        """An order that nothing more is expected of: `received`, `billed`, or `closed`."""
        order = await self.reload(PurchaseOrder, order_id)
        order.status, order.committed_total = status, None
        if status == "closed":
            order.closed_at, order.close_reason = datetime.now(UTC), "Synthetic reason"
        await self.session.commit()

    async def invoice(
        self, supplier_id: uuid.UUID, by: uuid.UUID, charge: int = 10, **values: Any
    ) -> uuid.UUID:
        """For customs alone, which matches nothing until its `status` says so."""
        number, ids = self.next(), self.ids()
        record: dict[str, Any] = {
            "number": f"SI-TEST-{number:03d}",
            "supplier_invoice_no": f"SYN-{number:03d}",
            "invoice_date": START,
            "currency_code": "EGP",
            "lines_total": charge,
            "tax_total": 0,
            "rounding": 0,
            "total": charge,
            "status": "exception",
        } | values
        if record["status"] != "matched":
            record = {"problems": [Problem(MatchProblem.NO_ORDER).kept()]} | record
        await self.add(SupplierInvoice(**ids, supplier_id=supplier_id, entered_by_id=by, **record))
        await self.add(
            SupplierInvoiceLine(
                **self.ids(),
                supplier_invoice_id=ids["id"],
                position=1,
                charge_kind="customs",
                amount=charge,
            )
        )
        return ids["id"]

    async def landed_cost(
        self, invoice_id: uuid.UUID, receipt_line_id: uuid.UUID, by: uuid.UUID, amount: int = 10
    ) -> uuid.UUID:
        """The charges of the invoice, over goods that aren't kept in stock."""
        ids = self.ids()
        await self.add(
            LandedCost(
                **ids,
                supplier_invoice_id=invoice_id,
                basis="value",
                exchange_rate=1,
                amount=amount,
                spread_by_id=by,
            )
        )
        await self.add(
            LandedCostLine(
                **self.ids(),
                landed_cost_id=ids["id"],
                goods_receipt_line_id=receipt_line_id,
                amount=amount,
                stock_value=0,
            )
        )
        return ids["id"]

    async def approved_by(
        self,
        *approvers: Person,
        conditions: dict[int, dict[str, Any]] | None = None,
        entity_type: str = PURCHASE_REQUEST,
    ) -> uuid.UUID:
        """The organization's request type for purchase requests, or for `entity_type`: one step
        for each approver, with the condition of its number, if any."""
        steps = [
            user_step(order, person, condition=(conditions or {}).get(order))
            for order, person in enumerate(approvers, start=1)
        ]
        workflow_id = await published_workflow(
            self.session, self.organization_id, steps, entity_type=entity_type
        )
        kind = await request_type(
            self.session, self.organization_id, workflow_id, None, entity_type=entity_type
        )
        await self.session.commit()
        return kind.id

    async def decide(
        self, client: httpx.AsyncClient, person: Person, action: str = "approve"
    ) -> None:
        """The person's latest approval task, decided."""
        task_id = await latest_task(self.session, person)
        response = await client.post(
            f"{TASKS}/{task_id}/actions/{action}",
            headers=self.caller(person, TASKS_ACT).headers,
            json={"comment": "Synthetic reason"},
        )
        assert response.status_code == 200, response.text


@dataclass(frozen=True)
class Api:
    """One caller's requests."""

    client: httpx.AsyncClient
    caller: Caller

    async def get(self, url: str, **params: Any) -> httpx.Response:
        return await self.client.get(url, params=params, headers=self.caller.headers)

    async def post(self, url: str, **body: Any) -> httpx.Response:
        return await self.client.post(url, json=body, headers=self.caller.headers)

    async def record(self, url: str, **body: Any) -> httpx.Response:
        """What needs an `Idempotency-Key`."""
        headers = self.caller.headers | {"Idempotency-Key": str(uuid.uuid7())}
        return await self.client.post(url, json=body, headers=headers)

    async def patch(self, url: str, **body: Any) -> httpx.Response:
        return await self.client.patch(url, json=body, headers=self.caller.headers)

    async def delete(self, url: str) -> httpx.Response:
        return await self.client.delete(url, headers=self.caller.headers)

    async def ids(self, url: str, **params: Any) -> list[str]:
        response = await self.get(url, **params)
        assert response.status_code == 200, response.text
        return [item["id"] for item in response.json()["items"]]


def made(response: httpx.Response) -> dict[str, Any]:
    assert response.status_code in {200, 201}, response.text
    record: dict[str, Any] = response.json()
    return record
