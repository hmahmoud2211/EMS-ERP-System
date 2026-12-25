"""Every endpoint of the module, with its access rule and a valid request for it (D-057)."""

import uuid
from dataclasses import dataclass, fields
from typing import Any, Final

from sqlalchemy import select

from app.modules.employees.tests.profiles import IBAN
from app.modules.procurement.models import (
    PURCHASE_ORDER,
    GoodsReceiptLine,
    PurchaseReturn,
    RfqSupplier,
)
from app.modules.procurement.permissions import (
    BANK_DETAILS_MANAGE,
    INSPECTIONS_RECORD,
    MATCH_EXCEPTIONS_APPROVE,
    ORDERS_CREATE,
    PRICES_VIEW,
    QUOTATIONS_COMPARE,
    RECEIPTS_CREATE,
    REQUESTS_CREATE,
    RFQS_MANAGE,
    SUPPLIER_INVOICES_MANAGE,
    SUPPLIER_INVOICES_VIEW,
    SUPPLIERS_APPROVE,
    SUPPLIERS_MANAGE,
    VIEW,
)
from app.modules.procurement.tests.support import (
    ACCOUNTS,
    CATEGORIES,
    DETAILS,
    INVOICES,
    MATCHING,
    ORDERS,
    PRICES,
    QUOTATIONS,
    RECEIPTS,
    REQUESTS,
    RETURNS,
    RFQS,
    START,
    SUPPLIERS,
    PurchasingOffice,
)
from tests.support.api import MEMBER, Endpoint

SUPPLIER_IMPORTS: Final = "/api/v1/supplier-imports"
# What the import endpoints are given: the test that expects them to succeed uploads it first.
IMPORT_FILE_ID: Final = uuid.uuid7()


@dataclass(frozen=True)
class ProcurementRecords:
    supplier_id: uuid.UUID
    idle_supplier_id: uuid.UUID
    category_id: uuid.UUID
    idle_category_id: uuid.UUID
    contact_id: uuid.UUID
    evaluation_id: uuid.UUID
    price_id: uuid.UUID
    product_id: uuid.UUID
    account_id: uuid.UUID
    approved_account_id: uuid.UUID
    request_id: uuid.UUID
    approved_request_id: uuid.UUID
    warehouse_id: uuid.UUID
    unit_id: uuid.UUID
    draft_rfq_id: uuid.UUID
    draft_asked_id: uuid.UUID
    rfq_id: uuid.UUID
    rfq_line_id: uuid.UUID
    asked_id: uuid.UUID
    asked_supplier_id: uuid.UUID
    quotation_id: uuid.UUID
    order_supplier_id: uuid.UUID
    order_request_id: uuid.UUID
    order_line_id: uuid.UUID
    order_id: uuid.UUID
    approved_order_id: uuid.UUID
    sent_order_id: uuid.UUID
    sent_line_id: uuid.UUID
    partial_order_id: uuid.UUID
    receipt_id: uuid.UUID
    receipt_line_id: uuid.UUID
    return_id: uuid.UUID
    invoice_id: uuid.UUID
    owed_invoice_id: uuid.UUID
    spread_invoice_id: uuid.UUID

    def id_of(self, resource: str) -> uuid.UUID:
        value: uuid.UUID = getattr(self, f"{resource}_id")
        return value


def placeholder_records() -> ProcurementRecords:
    """Random ids, for requests that are refused before any record is looked up."""
    return ProcurementRecords(*[uuid.uuid7() for _ in fields(ProcurementRecords)])


async def procurement_records(office: PurchasingOffice) -> ProcurementRecords:
    """The accounts are another supplier's, so that the first one can be deleted."""
    supplier_id, paid_id = await office.supplier(), await office.supplier()
    asker, approver = await office.person(), await office.person()
    await office.approved_by(approver)
    wanted_id = await office.request(asker.user_id, status="approved")
    quoting_id, asked_supplier_id = await office.supplier(), await office.supplier()
    draft_id = await office.rfq(wanted_id, quoting_id, status="draft")
    sent_id = await office.rfq(wanted_id, quoting_id, asked_supplier_id)
    asked = {
        (each.rfq_id, each.supplier_id): each.id
        for each in (await office.session.execute(select(RfqSupplier))).scalars()
    }
    [rfq_line_id] = await office.rfq_line_ids(sent_id)
    await office.approved_by(approver, entity_type=PURCHASE_ORDER)
    order_supplier_id = await office.approved_supplier()
    ordered_id = await office.request(asker.user_id, status="approved")
    [order_line_id] = await office.request_line_ids(ordered_id)
    order = (ordered_id, order_supplier_id, asker.user_id, (1, "10"))
    delivered = await office.request(asker.user_id, (5, 5), status="approved")
    placed: dict[str, Any] = {"status": "sent", "approved_by_id": approver.user_id}
    ordered = (delivered, order_supplier_id, asker.user_id, (2, "10"))
    sent_order_id = await office.order(*ordered, **placed)
    partial_order_id = await office.order(*ordered, **placed)
    receipt_id = await office.goods_receipt(partial_order_id, asker.user_id)
    receipt_line = select(GoodsReceiptLine.id).where(
        GoodsReceiptLine.goods_receipt_id == receipt_id
    )
    return_id = await office.add(
        PurchaseReturn(
            **office.ids(),
            number=f"PRT-TEST-{office.next():03d}",
            goods_receipt_id=receipt_id,
            returned_on=START,
            returned_by_id=asker.user_id,
            reason="damaged",
        )
    )
    receipt_line_id = (await office.session.execute(receipt_line)).scalar_one()
    invoices = [
        await office.invoice(order_supplier_id, asker.user_id, status=status)
        for status in ("exception", "matched", "matched")
    ]
    await office.landed_cost(invoices[2], receipt_line_id, asker.user_id)
    return ProcurementRecords(
        supplier_id=supplier_id,
        idle_supplier_id=await office.supplier(status="inactive"),
        category_id=await office.supplier_category(),
        idle_category_id=await office.supplier_category(status="inactive"),
        contact_id=await office.contact(supplier_id),
        evaluation_id=await office.evaluation(supplier_id),
        price_id=await office.price(supplier_id),
        product_id=await office.product(),
        account_id=await office.account(paid_id, asker.user_id),
        approved_account_id=await office.account(
            paid_id, asker.user_id, approved_by=approver.user_id
        ),
        request_id=await office.request(asker.user_id),
        approved_request_id=await office.request(asker.user_id, status="approved"),
        warehouse_id=await office.warehouse(),
        unit_id=await office.unit(),
        draft_rfq_id=draft_id,
        draft_asked_id=asked[draft_id, quoting_id],
        rfq_id=sent_id,
        rfq_line_id=rfq_line_id,
        asked_id=asked[sent_id, asked_supplier_id],
        asked_supplier_id=asked_supplier_id,
        quotation_id=await office.quotation(sent_id, quoting_id, "10"),
        order_supplier_id=order_supplier_id,
        order_request_id=ordered_id,
        order_line_id=order_line_id,
        order_id=await office.order(*order),
        approved_order_id=await office.order(
            *order, status="approved", approved_by_id=approver.user_id
        ),
        sent_order_id=sent_order_id,
        sent_line_id=(await office.order_line_ids(sent_order_id))[0],
        partial_order_id=partial_order_id,
        receipt_id=receipt_id,
        receipt_line_id=receipt_line_id,
        return_id=return_id,
        invoice_id=invoices[0],
        owed_invoice_id=invoices[1],
        spread_invoice_id=invoices[2],
    )


type ProcurementEndpoint = Endpoint[ProcurementRecords]


def _version(_: ProcurementRecords) -> dict[str, Any]:
    return {"version": 1}


def _noted(_: ProcurementRecords) -> dict[str, Any]:
    return {"version": 1, "note": "Synthetic"}


def _import_file(_: ProcurementRecords) -> dict[str, Any]:
    return {"file_id": str(IMPORT_FILE_ID)}


def _named(_: ProcurementRecords) -> dict[str, Any]:
    return {"name_en": "Synthetic newcomer"}


def _renamed(_: ProcurementRecords) -> dict[str, Any]:
    return {"version": 1, "name_en": "Synthetic, renamed"}


def _entry(_: ProcurementRecords) -> dict[str, Any]:
    return {"code": f"SYN-{uuid.uuid7().hex[-10:]}", "name_en": "Synthetic"}


def _contact(_: ProcurementRecords) -> dict[str, Any]:
    return {"name": "Synthetic contact"}


def _evaluation(_: ProcurementRecords) -> dict[str, Any]:
    scores = {"quality": 5, "delivery": 4, "price": 3, "service": 5}
    return {"evaluated_on": "2026-01-01"} | scores


def _price(records: ProcurementRecords) -> dict[str, Any]:
    return {
        "supplier_id": str(records.supplier_id),
        "product_id": str(records.product_id),
        "unit_price": "12.50",
        "currency_code": "EGP",
        "valid_from": "2026-01-01",
    }


def _account(records: ProcurementRecords) -> dict[str, Any]:
    return DETAILS | {"supplier_id": str(records.supplier_id), "number": IBAN}


def _request(records: ProcurementRecords) -> dict[str, Any]:
    line = {"description": "Synthetic", "unit_id": str(records.unit_id), "quantity": "2"}
    return {
        "title": "Synthetic request",
        "warehouse_id": str(records.warehouse_id),
        "currency_code": "EGP",
        "lines": [line],
    }


def _rfq(records: ProcurementRecords) -> dict[str, Any]:
    return {
        "purchase_request_id": str(records.approved_request_id),
        "suppliers": [{"supplier_id": str(records.supplier_id)}],
    }


def _quotation(records: ProcurementRecords) -> dict[str, Any]:
    return {
        "rfq_id": str(records.rfq_id),
        "supplier_id": str(records.asked_supplier_id),
        "received_on": "2026-01-01",
        "currency_code": "EGP",
        "lines": [{"rfq_line_id": str(records.rfq_line_id), "unit_price": "9"}],
    }


def _selected(records: ProcurementRecords) -> dict[str, Any]:
    return {"version": 1, "quotation_id": str(records.quotation_id), "reason": "Synthetic"}


def _order(records: ProcurementRecords) -> dict[str, Any]:
    line = {"request_line_id": str(records.order_line_id), "quantity": "1", "unit_price": "9"}
    return {
        "purchase_request_id": str(records.order_request_id),
        "supplier_id": str(records.order_supplier_id),
        "currency_code": "EGP",
        "lines": [line],
    }


def _delivery(records: ProcurementRecords) -> dict[str, Any]:
    return {
        "purchase_order_id": str(records.sent_order_id),
        "received_on": "2026-01-01",
        "lines": [{"order_line_id": str(records.sent_line_id), "quantity": "1"}],
    }


def _inspection(records: ProcurementRecords) -> dict[str, Any]:
    line = {"receipt_line_id": str(records.receipt_line_id)}
    line |= {"accepted_quantity": "1", "rejected_quantity": "0"}
    return {"inspected_on": "2026-01-02", "lines": [line]}


def _return(records: ProcurementRecords) -> dict[str, Any]:
    line = {"receipt_line_id": str(records.receipt_line_id), "quantity": "1"}
    return {
        "goods_receipt_id": str(records.receipt_id),
        "returned_on": "2026-01-02",
        "reason": "damaged",
        "lines": [line],
    }


def _invoice(records: ProcurementRecords) -> dict[str, Any]:
    """For an order that nothing came for."""
    line = {"order_line_id": str(records.sent_line_id), "quantity": "1", "unit_price": "10"}
    return {
        "supplier_invoice_no": "SYN-NEW",
        "purchase_order_id": str(records.sent_order_id),
        "invoice_date": "2026-01-01",
        "currency_code": "EGP",
        "lines": [line],
        "tax_total": "0",
        "total": "10",
    }


def _spreading(records: ProcurementRecords) -> dict[str, Any]:
    return {"version": 1, "goods_receipt_ids": [str(records.receipt_id)], "basis": "value"}


def _tolerances(_: ProcurementRecords) -> dict[str, Any]:
    return {"quantity_tolerance_percent": "1", "price_tolerance_percent": "2.5"}


def _closing(_: ProcurementRecords) -> dict[str, Any]:
    """The receipt changed the order once."""
    return {"version": 2, "reason": "Synthetic"}


def _reasoned(_: ProcurementRecords) -> dict[str, Any]:
    return {"version": 1, "reason": "Synthetic"}


def _actions(
    path: str, permission: str, *actions: tuple[str, str, Any]
) -> tuple[ProcurementEndpoint, ...]:
    return tuple(
        Endpoint("POST", f"{path}/{{id}}/actions/{action}", permission, resource, body)
        for action, resource, body in actions
    )


_SUPPLIER: Final = f"{SUPPLIERS}/{{id}}"
_CONTACTS: Final = f"{SUPPLIERS}/{{parent}}/contacts"
_EVALUATIONS: Final = f"{SUPPLIERS}/{{parent}}/evaluations"

SUPPLIER_ENDPOINTS: Final[tuple[ProcurementEndpoint, ...]] = (
    Endpoint("GET", SUPPLIERS, VIEW, "supplier"),
    Endpoint("POST", SUPPLIERS, SUPPLIERS_MANAGE, "supplier", _named),
    Endpoint(
        "POST",
        f"{SUPPLIER_IMPORTS}/actions/check",
        SUPPLIERS_MANAGE,
        "supplier",
        _import_file,
    ),
    Endpoint("POST", SUPPLIER_IMPORTS, SUPPLIERS_MANAGE, "supplier", _import_file),
    Endpoint("GET", _SUPPLIER, VIEW, "supplier"),
    Endpoint("PATCH", _SUPPLIER, SUPPLIERS_MANAGE, "supplier", _renamed),
    Endpoint("DELETE", _SUPPLIER, SUPPLIERS_MANAGE, "supplier"),
    *_actions(
        *(SUPPLIERS, SUPPLIERS_MANAGE),
        *(("activate", "idle_supplier", _version), ("deactivate", "supplier", _version)),
    ),
    *_actions(
        *(SUPPLIERS, SUPPLIERS_APPROVE),
        *(("approve", "supplier", _version), ("refuse", "supplier", _noted)),
    ),
    Endpoint("GET", f"{_SUPPLIER}/contacts", VIEW, "supplier"),
    Endpoint("POST", f"{_SUPPLIER}/contacts", SUPPLIERS_MANAGE, "supplier", _contact),
    Endpoint(
        *("PATCH", f"{_CONTACTS}/{{id}}", SUPPLIERS_MANAGE, "contact"),
        body=lambda _: {"version": 1, "job_title": "Synthetic"},
        parent="supplier",
    ),
    Endpoint(*("DELETE", f"{_CONTACTS}/{{id}}", SUPPLIERS_MANAGE, "contact"), parent="supplier"),
    Endpoint("GET", f"{_SUPPLIER}/evaluations", VIEW, "supplier"),
    Endpoint("POST", f"{_SUPPLIER}/evaluations", SUPPLIERS_MANAGE, "supplier", _evaluation),
    Endpoint(
        *("DELETE", f"{_EVALUATIONS}/{{id}}", SUPPLIERS_MANAGE, "evaluation"), parent="supplier"
    ),
    Endpoint("GET", CATEGORIES, VIEW, "category"),
    Endpoint("POST", CATEGORIES, SUPPLIERS_MANAGE, "category", _entry),
    Endpoint("GET", f"{CATEGORIES}/{{id}}", VIEW, "category"),
    Endpoint("PATCH", f"{CATEGORIES}/{{id}}", SUPPLIERS_MANAGE, "category", _renamed),
    Endpoint("DELETE", f"{CATEGORIES}/{{id}}", SUPPLIERS_MANAGE, "category"),
    *_actions(
        *(CATEGORIES, SUPPLIERS_MANAGE),
        *(("activate", "idle_category", _version), ("deactivate", "category", _version)),
    ),
    Endpoint("GET", PRICES, PRICES_VIEW, "price"),
    Endpoint("POST", PRICES, SUPPLIERS_MANAGE, "price", _price),
    Endpoint("GET", f"{PRICES}/{{id}}", PRICES_VIEW, "price"),
    Endpoint(
        *("PATCH", f"{PRICES}/{{id}}", SUPPLIERS_MANAGE, "price"),
        body=lambda _: {"version": 1, "unit_price": "11"},
    ),
    Endpoint("DELETE", f"{PRICES}/{{id}}", SUPPLIERS_MANAGE, "price"),
    Endpoint("GET", ACCOUNTS, BANK_DETAILS_MANAGE, "account"),
    Endpoint("POST", ACCOUNTS, BANK_DETAILS_MANAGE, "account", _account),
    Endpoint("GET", f"{ACCOUNTS}/{{id}}", BANK_DETAILS_MANAGE, "account"),
    Endpoint("GET", f"{ACCOUNTS}/{{id}}/number", BANK_DETAILS_MANAGE, "account"),
    *_actions(
        *(ACCOUNTS, BANK_DETAILS_MANAGE),
        *(("approve", "account", _version), ("reject", "account", _noted)),
        *(("cancel", "account", _version), ("close", "approved_account", _version)),
    ),
)
# Within the reach of a grant (`test_request_scopes`), and read by approvers without one.
REQUEST_ENDPOINTS: Final[tuple[ProcurementEndpoint, ...]] = (
    Endpoint("GET", REQUESTS, VIEW, "request"),
    Endpoint("POST", REQUESTS, REQUESTS_CREATE, "request", _request),
    Endpoint("GET", f"{REQUESTS}/{{id}}", MEMBER, "request"),
    Endpoint(
        *("PATCH", f"{REQUESTS}/{{id}}", REQUESTS_CREATE, "request"),
        body=lambda _: {"version": 1, "title": "Synthetic, renamed"},
    ),
    Endpoint("DELETE", f"{REQUESTS}/{{id}}", REQUESTS_CREATE, "request"),
    *_actions(
        *(REQUESTS, REQUESTS_CREATE),
        *(("submit", "request", _version), ("withdraw", "request", _version)),
        ("cancel", "approved_request", _reasoned),
    ),
)
_ASKED: Final = f"{RFQS}/{{parent}}/suppliers/{{id}}"
# Seen by whoever sees the purchase request. Changing one, and every price, is for a grant of the
# whole organization.
RFQ_ENDPOINTS: Final[tuple[ProcurementEndpoint, ...]] = (
    Endpoint("GET", RFQS, VIEW, "rfq"),
    Endpoint("POST", RFQS, RFQS_MANAGE, "rfq", _rfq),
    Endpoint("GET", f"{RFQS}/{{id}}", VIEW, "rfq"),
    Endpoint(
        *("PATCH", f"{RFQS}/{{id}}", RFQS_MANAGE, "draft_rfq"),
        body=lambda _: {"version": 1, "title": "Synthetic, renamed"},
    ),
    Endpoint("DELETE", f"{RFQS}/{{id}}", RFQS_MANAGE, "draft_rfq"),
    Endpoint(
        *("POST", f"{RFQS}/{{id}}/suppliers", RFQS_MANAGE, "draft_rfq"),
        body=lambda records: {"supplier_id": str(records.supplier_id)},
    ),
    Endpoint("DELETE", _ASKED, RFQS_MANAGE, "draft_asked", parent="draft_rfq"),
    Endpoint(
        *("POST", f"{_ASKED}/actions/decline", RFQS_MANAGE, "asked"),
        body=lambda _: {"note": "Synthetic"},
        parent="rfq",
    ),
    *_actions(
        *(RFQS, RFQS_MANAGE),
        *(("send", "draft_rfq", _version), ("cancel", "rfq", _reasoned)),
    ),
    Endpoint("GET", f"{RFQS}/{{id}}/comparison", PRICES_VIEW, "rfq"),
    *_actions(RFQS, QUOTATIONS_COMPARE, ("select", "rfq", _selected)),
    Endpoint("GET", QUOTATIONS, PRICES_VIEW, "quotation"),
    Endpoint("POST", QUOTATIONS, RFQS_MANAGE, "quotation", _quotation),
    Endpoint("GET", f"{QUOTATIONS}/{{id}}", PRICES_VIEW, "quotation"),
    Endpoint(
        *("PATCH", f"{QUOTATIONS}/{{id}}", RFQS_MANAGE, "quotation"),
        body=lambda _: {"version": 1, "delivery_cost": "5"},
    ),
    Endpoint("DELETE", f"{QUOTATIONS}/{{id}}", RFQS_MANAGE, "quotation"),
)
# Seen by whoever sees the purchase request, and by its approvers while they decide.
ORDER_ENDPOINTS: Final[tuple[ProcurementEndpoint, ...]] = (
    Endpoint("GET", ORDERS, VIEW, "order"),
    Endpoint("GET", f"{ORDERS}/commitments", PRICES_VIEW, "order"),
    Endpoint("POST", ORDERS, ORDERS_CREATE, "order", _order),
    Endpoint("GET", f"{ORDERS}/{{id}}", MEMBER, "order"),
    Endpoint(
        *("PATCH", f"{ORDERS}/{{id}}", ORDERS_CREATE, "order"),
        body=lambda _: {"version": 1, "shipping_method": "Synthetic truck"},
    ),
    Endpoint("DELETE", f"{ORDERS}/{{id}}", ORDERS_CREATE, "order"),
    *_actions(
        *(ORDERS, ORDERS_CREATE),
        *(("submit", "order", _version), ("withdraw", "order", _version)),
        *(("send", "approved_order", _version), ("revise", "approved_order", _reasoned)),
        *(("cancel", "approved_order", _reasoned), ("close", "partial_order", _closing)),
    ),
)
# Within the reach of a grant (`test_receipts_api`, `test_returns_api`).
RECEIPT_ENDPOINTS: Final[tuple[ProcurementEndpoint, ...]] = (
    Endpoint("GET", RECEIPTS, VIEW, "receipt"),
    Endpoint("POST", RECEIPTS, RECEIPTS_CREATE, "receipt", _delivery, keyed=True),
    Endpoint("GET", f"{RECEIPTS}/{{id}}", VIEW, "receipt"),
    Endpoint(
        *("POST", f"{RECEIPTS}/{{id}}/inspections", INSPECTIONS_RECORD, "receipt", _inspection),
        keyed=True,
    ),
    Endpoint("GET", RETURNS, VIEW, "return"),
    Endpoint("POST", RETURNS, RECEIPTS_CREATE, "return", _return, keyed=True),
    Endpoint("GET", f"{RETURNS}/{{id}}", VIEW, "return"),
)
# All amounts, so only for a grant of the whole organization.
INVOICE_ENDPOINTS: Final[tuple[ProcurementEndpoint, ...]] = (
    Endpoint("GET", INVOICES, SUPPLIER_INVOICES_VIEW, "invoice"),
    Endpoint("POST", INVOICES, SUPPLIER_INVOICES_MANAGE, "invoice", _invoice, keyed=True),
    Endpoint("GET", f"{INVOICES}/{{id}}", SUPPLIER_INVOICES_VIEW, "invoice"),
    *_actions(
        *(INVOICES, SUPPLIER_INVOICES_MANAGE),
        *(("match", "invoice", _version), ("cancel", "invoice", _reasoned)),
        ("spread-charges", "owed_invoice", _spreading),
        ("undo-spread", "spread_invoice", _version),
    ),
    *_actions(
        *(INVOICES, MATCH_EXCEPTIONS_APPROVE),
        *(("approve", "invoice", _version), ("reject", "invoice", _noted)),
    ),
    Endpoint("GET", MATCHING, SUPPLIER_INVOICES_VIEW, "invoice"),
    Endpoint("PUT", MATCHING, MATCH_EXCEPTIONS_APPROVE, "invoice", _tolerances),
)
ENDPOINTS: Final = (
    *SUPPLIER_ENDPOINTS,
    *REQUEST_ENDPOINTS,
    *RFQ_ENDPOINTS,
    *ORDER_ENDPOINTS,
    *RECEIPT_ENDPOINTS,
    *INVOICE_ENDPOINTS,
)
# A draft has no approval to withdraw.
NEEDS_AN_APPROVAL: Final = frozenset(
    f"{path}/{{id}}/actions/withdraw" for path in (REQUESTS, ORDERS)
)
# What only whoever asked for it may do.
OWN_ONLY: Final = frozenset({f"{ACCOUNTS}/{{id}}/actions/cancel"})
