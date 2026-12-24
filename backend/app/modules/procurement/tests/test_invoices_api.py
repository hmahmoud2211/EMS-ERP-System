"""Suppliers' invoices (D-171, BUSINESS_WORKFLOWS B9): entered once, and matched against the order
and what came."""

import uuid
from datetime import timedelta
from decimal import Decimal
from typing import Any

import httpx
from sqlalchemy import select

from app.modules.documents.tests.support import Library
from app.modules.procurement.models import SUPPLIER_INVOICE, PurchaseOrder
from app.modules.procurement.permissions import (
    MATCH_EXCEPTIONS_APPROVE,
    SUPPLIER_INVOICES_VIEW,
    VIEW,
)
from app.modules.procurement.tests.support import (
    INVOICES,
    MATCHING,
    ORDERS,
    RECEIPTS,
    START,
    Api,
    PurchasingOffice,
    made,
)
from app.modules.procurement.tests.yard import Yard
from app.shared.models.audit import AuditEvent
from tests.support.access import Caller
from tests.support.api import error_code, field_errors

DELIVERY = {"kind": "delivery", "amount": "20"}
CUSTOMS = {"kind": "customs", "amount": "30"}


async def _all_came(yard: Yard) -> dict[str, Any]:
    numbers = {"serial_numbers": ["S-1", "S-2"]}
    return made(await yard.receive(yard.goods(0, "10"), yard.goods(1, "2", **numbers)))


async def test_one_that_matches_may_be_paid_at_once(yard: Yard) -> None:
    await _all_came(yard)
    lines = yard.billed(0, "10", "5"), yard.billed(1, "2", "100")
    values = {"charges": [DELIVERY], "tax_total": "37.80", "note": "Synthetic"}
    invoice = made(await yard.invoice(*lines, **values))
    assert invoice["number"].startswith("SI-")
    assert (invoice["status"], invoice["problems"]) == ("matched", [])
    assert Decimal(invoice["total"]["amount"]) == Decimal("307.8")
    assert Decimal(invoice["lines_total"]) == 270
    assert [Decimal(each["amount"]) for each in invoice["lines"]] == [50, 200]
    assert Decimal(invoice["lines"][0]["received_quantity"]) == 10
    order = await yard.order()
    assert order["status"] == "billed"
    assert [Decimal(each["billed_quantity"]) for each in order["lines"]] == [10, 2]


async def test_the_same_invoice_is_not_entered_twice(yard: Yard, office: PurchasingOffice) -> None:
    """However it is spelled, and whoever enters it."""
    await _all_came(yard)
    first = made(await yard.invoice(yard.billed(0, "4", "5"), supplier_invoice_no="Inv 7/26"))
    again = await yard.invoice(yard.billed(0, "4", "5"), supplier_invoice_no="INV7/26")
    assert error_code(again) == (409, "duplicate_record")
    assert field_errors(again) == {("supplier_invoice_no", "not_unique")}
    alone = {"purchase_order_id": None, "supplier_id": first["supplier"]["id"]}
    alone |= {"charges": [CUSTOMS], "supplier_invoice_no": "inv 7/26"}
    assert error_code(await yard.invoice(**alone)) == (409, "duplicate_record")
    # Another supplier has numbers of its own.
    made(await yard.invoice(**alone | {"supplier_id": str(await office.supplier())}))
    made(await yard.act(first, "cancel", reason="Synthetic mistake"))
    made(await yard.invoice(yard.billed(0, "4", "5"), supplier_invoice_no="INV7/26"))


async def test_a_key_enters_once(yard: Yard) -> None:
    headers = yard.api.caller.headers | {"Idempotency-Key": str(uuid.uuid7())}
    body = yard.bill(yard.billed(0, "4", "5"))
    first = await yard.api.client.post(INVOICES, json=body, headers=headers)
    again = await yard.api.client.post(INVOICES, json=body, headers=headers)
    assert made(first)["id"] == made(again)["id"]
    keyless = await yard.api.post(INVOICES, **body)
    assert field_errors(keyless) == {("Idempotency-Key", "required")}


async def test_goods_that_come_later_make_it_match(yard: Yard) -> None:
    invoice = made(await yard.invoice(yard.billed(0, "10", "5")))
    assert invoice["status"] == "exception"
    [problem] = invoice["problems"]
    assert (problem["problem"], problem["order_line_id"]) == (
        *("quantity_over_received",),
        str(yard.line_ids[0]),
    )
    assert (float(problem["billed"]), float(problem["expected"])) == (10, 0)
    # The supplier still has the order, which is neither billed nor received.
    assert (await yard.order())["status"] == "sent"
    same = made(await yard.act(invoice, "match"))
    assert same["status"] == "exception"
    await _all_came(yard)
    matched = made(await yard.act(same, "match"))
    assert (matched["status"], matched["problems"]) == ("matched", [])
    order = await yard.order()
    # The other line is still to be billed.
    assert (order["status"], float(order["lines"][0]["billed_quantity"])) == ("received", 10)
    assert error_code(await yard.act(matched, "match")) == (409, "invalid_state_transition")


async def test_what_went_back_is_not_owed(yard: Yard) -> None:
    came = made(await yard.receive(yard.goods(0, "10")))
    line = {"receipt_line_id": came["lines"][0]["id"], "quantity": "3"}
    made(await yard.send_back(came["id"], line | {"location_id": str(yard.bin_id)}))
    invoice = made(await yard.invoice(yard.billed(0, "10", "5")))
    [problem] = invoice["problems"]
    assert Decimal(problem["expected"]) == 7


async def test_invoices_of_one_order_count_together(yard: Yard) -> None:
    await _all_came(yard)
    first = made(await yard.invoice(yard.billed(0, "6", "5"), charges=[DELIVERY]))
    assert first["status"] == "matched"
    second = {"supplier_invoice_no": "SYN-INV-2", "charges": [DELIVERY]}
    invoice = made(await yard.invoice(yard.billed(0, "6", "5"), **second))
    problems = {each["problem"]: Decimal(each["billed"]) for each in invoice["problems"]}
    assert problems == {"quantity_over_received": 12, "delivery_over_order": 40}
    made(await yard.act(first, "cancel", reason="Synthetic"))
    assert made(await yard.act(invoice, "match"))["status"] == "matched"


async def test_an_order_is_billed_until_its_invoice_is_cancelled(yard: Yard) -> None:
    await _all_came(yard)
    lines = yard.billed(0, "10", "5"), yard.billed(1, "2", "100")
    invoice = made(await yard.invoice(*lines))
    assert (await yard.order())["status"] == "billed"
    assert await yard.api.ids(ORDERS, status="billed") == [str(yard.order_id)]
    cancelled = made(await yard.act(invoice, "cancel", reason="Synthetic"))
    assert (cancelled["status"], cancelled["cancel_reason"]) == ("cancelled", "Synthetic")
    order = await yard.order()
    assert (order["status"], float(order["lines"][0]["billed_quantity"])) == ("received", 0)
    again = await yard.act(cancelled, "cancel", reason="Synthetic")
    assert error_code(again) == (409, "invalid_state_transition")


async def test_goods_of_a_billed_order_go_back(yard: Yard) -> None:
    came = await _all_came(yard)
    lines = yard.billed(0, "10", "5"), yard.billed(1, "2", "100")
    made(await yard.invoice(*lines))
    line = {"receipt_line_id": came["lines"][0]["id"], "quantity": "1"}
    made(await yard.send_back(came["id"], line | {"location_id": str(yard.bin_id)}))
    assert (await yard.order())["status"] == "partially_received"
    made(await yard.receive(yard.goods(0, "1")))
    assert (await yard.order())["status"] == "billed"


async def test_an_order_with_an_invoice_stays_as_it_is(
    api: Api, office: PurchasingOffice, yard: Yard
) -> None:
    """The invoice was compared with it."""
    invoice = made(await yard.invoice(yard.billed(0, "1", "5")))
    order = await yard.order()
    values = {"version": order["version"], "reason": "Synthetic"}
    for action in ("revise", "cancel"):
        refused = await api.post(f"{ORDERS}/{yard.order_id}/actions/{action}", **values)
        assert error_code(refused) == (409, "procurement.already_invoiced")
    made(await yard.act(invoice, "cancel", reason="Synthetic"))
    made(await api.post(f"{ORDERS}/{yard.order_id}/actions/cancel", **values))
    late = await yard.invoice(yard.billed(0, "1", "5"))
    assert error_code(late) == (409, "procurement.order_not_sent")


async def test_the_tolerances_are_the_organizations(yard: Yard, api: Api) -> None:
    await _all_came(yard)
    settings = made(await api.get(MATCHING))
    assert {Decimal(value) for value in settings.values()} == {Decimal(0)}
    dear = made(await yard.invoice(yard.billed(0, "10", "5.10")))
    assert [each["problem"] for each in dear["problems"]] == ["price_over_order"]
    chosen = {"quantity_tolerance_percent": "0", "price_tolerance_percent": "2"}
    response = await api.client.put(MATCHING, json=chosen, headers=api.caller.headers)
    assert Decimal(made(response)["price_tolerance_percent"]) == 2
    assert made(await yard.act(dear, "match"))["status"] == "matched"
    for wrong in ("-1", "100.01", "1.001"):
        body = chosen | {"price_tolerance_percent": wrong}
        refused = await api.client.put(MATCHING, json=body, headers=api.caller.headers)
        assert refused.status_code == 422


async def test_the_paper_has_to_add_up(yard: Yard) -> None:
    """To its own rounding: neither its tax nor its total is worked out here."""
    line = yard.billed(0, "3", "3.335")
    off = await yard.invoice(line, total="10.05")
    assert field_errors(off) == {("total", "incorrect")}
    invoice = made(await yard.invoice(line, tax_total="1.4", total="11.40"))
    assert Decimal(invoice["lines"][0]["amount"]) == Decimal("10.01")
    assert Decimal(invoice["rounding"]) == Decimal("-0.01")


async def test_what_is_wrong_is_told(yard: Yard, office: PurchasingOffice) -> None:
    line = yard.billed(0, "1", "5")
    stranger = str(await office.supplier())
    for values, error in (
        ({"invoice_date": "2999-01-01"}, ("invoice_date", "out_of_range")),
        ({"due_date": "2026-01-02"}, ("due_date", "out_of_range")),
        ({"currency_code": "USD"}, ("currency_code", "incorrect")),
        ({"supplier_id": stranger}, ("supplier_id", "incorrect")),
        ({"purchase_order_id": str(uuid.uuid7())}, ("purchase_order_id", "invalid_reference")),
        ({"purchase_order_id": None}, ("supplier_id", "required")),
        (
            {"purchase_order_id": None, "supplier_id": stranger},
            ("lines.0.order_line_id", "invalid_reference"),
        ),
        (
            {"purchase_order_id": None, "supplier_id": str(uuid.uuid7())},
            ("supplier_id", "invalid_reference"),
        ),
    ):
        assert field_errors(await yard.invoice(line, **values)) == {error}, values
    assert field_errors(await yard.invoice()) == {("lines", "required")}
    for unsaid in ("-/-", "ــ", "َ"):
        unnumbered = await yard.invoice(line, supplier_invoice_no=unsaid)
        assert field_errors(unnumbered) == {("supplier_invoice_no", "incorrect")}


async def test_is_due_as_the_order_agreed(yard: Yard, office: PurchasingOffice) -> None:
    first = made(await yard.invoice(yard.billed(0, "1", "5")))
    assert first["due_date"] is None
    order = await office.reload(PurchaseOrder, yard.order_id)
    order.payment_terms_days = 30
    await office.session.commit()
    second = made(await yard.invoice(yard.billed(0, "1", "5"), supplier_invoice_no="SYN-2"))
    assert second["due_date"] == str(START + timedelta(days=32))
    third = {"supplier_invoice_no": "SYN-3", "due_date": "2026-01-20"}
    stated = made(await yard.invoice(yard.billed(0, "1", "5"), **third))
    assert stated["due_date"] == "2026-01-20"
    assert set(await yard.api.ids(INVOICES, purchase_order_id=str(yard.order_id))) == {
        *(first["id"], second["id"], stated["id"])
    }
    assert await yard.api.ids(INVOICES, due_date__lte="2026-01-31") == [stated["id"]]


async def test_only_whoever_sees_invoices_finds_one(
    client: httpx.AsyncClient, yard: Yard, office: PurchasingOffice
) -> None:
    """Seeing the order isn't enough, and seeing the invoice needs no more."""
    invoice = made(await yard.invoice(yard.billed(0, "1", "5"), supplier_invoice_no="SYN-Q-77"))
    url = f"{INVOICES}/{invoice['id']}"
    accountant = Api(client, office.caller(await office.person(), SUPPLIER_INVOICES_VIEW))
    read = made(await accountant.get(url))
    assert (read["can_manage"], read["can_decide"]) == (False, False)
    keeper = Api(client, office.caller(await office.person(), VIEW))
    assert error_code(await keeper.get(url)) == (403, "permission_denied")
    found = {"q": "Q-77"}
    assert await yard.api.ids(INVOICES, **found) == [invoice["id"]]
    for api, seen in ((yard.api, True), (keeper, False)):
        assert (invoice["id"] in str(made(await api.get("/api/v1/search", **found)))) is seen


async def test_keeps_its_paper(
    client: httpx.AsyncClient, yard: Yard, office: PurchasingOffice, manager: Caller
) -> None:
    invoice = made(await yard.invoice(yard.billed(0, "1", "5")))
    person = await office.person()
    library = Library(office.session, office.staff, office.grants)
    document_id = str(await library.document(person, title="Synthetic invoice"))
    record = {"record_type": SUPPLIER_INVOICE, "record_id": invoice["id"]}
    body = record | {"document_id": document_id}
    viewer = Api(client, office.caller(person, SUPPLIER_INVOICES_VIEW, "documents.view"))
    refused = await viewer.post("/api/v1/document-links", **body)
    assert refused.status_code in {403, 422}, refused.text
    codes = ("procurement.supplier_invoices.manage", SUPPLIER_INVOICES_VIEW, "documents.view")
    made(await Api(client, office.caller(person, *codes)).post("/api/v1/document-links", **body))


async def test_the_audit_trail_keeps_no_amount(yard: Yard, office: PurchasingOffice) -> None:
    invoice = made(await yard.invoice(yard.billed(0, "1", "5.4321")))
    of_invoice = select(AuditEvent).where(AuditEvent.entity_id == uuid.UUID(invoice["id"]))
    events = (await office.session.execute(of_invoice)).scalars().all()
    assert events
    assert "5.43" not in str([each.changes for each in events])


async def test_a_receipt_says_what_an_order_is_worth_only_to_some(
    client: httpx.AsyncClient, yard: Yard, office: PurchasingOffice
) -> None:
    receipt = await _all_came(yard)
    assert Decimal(receipt["lines"][0]["landed_cost"]) == 0
    keeper = Api(client, office.caller(await office.person(), VIEW))
    read = made(await keeper.get(f"{RECEIPTS}/{receipt['id']}"))
    assert read["lines"][0]["landed_cost"] is None
    decider = Api(client, office.caller(await office.person(), MATCH_EXCEPTIONS_APPROVE))
    assert error_code(await decider.get(MATCHING)) == (403, "permission_denied")
