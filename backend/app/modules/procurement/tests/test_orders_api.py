"""Purchase orders (D-169, BUSINESS_WORKFLOWS B6): made from a selected quotation or directly, never
for more than was approved, sent, revised, and cancelled, and what they commit to."""

import uuid
from typing import Any

import httpx
import pytest

from app.modules.documents.tests.support import Library
from app.modules.procurement.models import PURCHASE_ORDER, PurchaseOrder
from app.modules.procurement.permissions import ORDERS_CREATE, PRICES_VIEW, VIEW
from app.modules.procurement.tests.support import (
    ORDERS,
    REQUESTS,
    RFQS,
    SUPPLIERS,
    Api,
    PurchasingOffice,
    made,
)
from tests.support.access import Caller
from tests.support.api import error_code, field_errors

COMMITMENTS = f"{ORDERS}/commitments"
LINKS = "/api/v1/document-links"


@pytest.fixture
async def request_id(office: PurchasingOffice) -> uuid.UUID:
    """Of 3 of one thing, and 10 of another."""
    asker = await office.person()
    return await office.request(asker.user_id, (3, 10), status="approved", title="Synthetic pumps")


@pytest.fixture
async def supplier_id(office: PurchasingOffice) -> uuid.UUID:
    return await office.approved_supplier()


@pytest.fixture
async def body(
    office: PurchasingOffice, request_id: uuid.UUID, supplier_id: uuid.UUID
) -> dict[str, Any]:
    """An order without a quotation, for all of the first line and part of the second."""
    first, second = await office.request_line_ids(request_id)
    return {
        "purchase_request_id": str(request_id),
        "supplier_id": str(supplier_id),
        "currency_code": "EGP",
        "delivery_cost": "5",
        "lines": [
            {"request_line_id": str(first), "quantity": "3", "unit_price": "10"},
            {"request_line_id": str(second), "quantity": "4", "unit_price": "2.5"},
        ],
    }


@pytest.fixture
async def rfq_id(
    office: PurchasingOffice, request_id: uuid.UUID, supplier_id: uuid.UUID, manager: Caller
) -> uuid.UUID:
    """With the supplier's quotation selected, and another supplier's."""
    other_id = await office.supplier()
    rfq_id = await office.rfq(request_id, supplier_id, other_id)
    quotation_id = await office.quotation(
        *(rfq_id, supplier_id, "10", "2"), delivery_cost=7, payment_terms_days=30
    )
    await office.quotation(rfq_id, other_id, "11", "3")
    await office.selection(rfq_id, quotation_id, manager.user_id)
    return rfq_id


async def _approved(
    office: PurchasingOffice, manager: Caller, request_id: uuid.UUID, *lines: Any, **values: Any
) -> uuid.UUID:
    values = {"status": "approved", "supplier_id": None} | values
    supplier_id = values.pop("supplier_id") or await office.approved_supplier()
    approver = await office.person()
    return await office.order(
        *(request_id, supplier_id, manager.user_id, *lines),
        approved_by_id=approver.user_id,
        **values,
    )


async def test_is_made_from_the_selected_quotation(
    api: Api, rfq_id: uuid.UUID, supplier_id: uuid.UUID
) -> None:
    order = made(await api.post(ORDERS, rfq_id=str(rfq_id)))
    assert order["supplier"]["id"] == str(supplier_id)
    assert (order["title"], order["status"], order["revision_no"]) == (
        *("Synthetic pumps", "draft"),
        1,
    )
    assert (order["payment_terms_days"], order["price_basis"]) == (30, "quoted")
    lines = [(each["quantity"], each["unit_price"], each["amount"]) for each in order["lines"]]
    assert [tuple(float(each) for each in line) for line in lines] == [(3, 10, 30), (10, 2, 20)]
    assert float(order["total"]["amount"]) == 57
    assert order["committed"] is None
    # All of it is ordered now.
    again = await api.post(ORDERS, rfq_id=str(rfq_id))
    assert error_code(again) == (409, "procurement.already_ordered")


async def test_the_rest_of_a_quotation_is_ordered_later(
    api: Api, office: PurchasingOffice, request_id: uuid.UUID, rfq_id: uuid.UUID
) -> None:
    [first, _] = await office.request_line_ids(request_id)
    line = {"request_line_id": str(first), "quantity": "2"}
    part = made(await api.post(ORDERS, rfq_id=str(rfq_id), lines=[line], delivery_cost="0"))
    assert float(part["total"]["amount"]) == 20
    rest = made(await api.post(ORDERS, rfq_id=str(rfq_id)))
    assert [float(each["quantity"]) for each in rest["lines"]] == [1, 10]


async def test_a_price_above_the_quotation_is_told(
    api: Api, office: PurchasingOffice, request_id: uuid.UUID, rfq_id: uuid.UUID
) -> None:
    [first, _] = await office.request_line_ids(request_id)
    line = {"request_line_id": str(first), "quantity": "1", "unit_price": "10.01"}
    order = made(await api.post(ORDERS, rfq_id=str(rfq_id), lines=[line]))
    assert order["price_basis"] == "above_quotation"
    assert float(order["lines"][0]["quoted_unit_price"]) == 10
    line["unit_price"] = "9"
    url = f"{ORDERS}/{order['id']}"
    changed = made(await api.patch(url, version=order["version"], lines=[line]))
    assert changed["price_basis"] == "quoted"
    dearer = made(await api.patch(url, version=changed["version"], delivery_cost="7.5"))
    assert dearer["price_basis"] == "above_quotation"


async def test_is_made_without_a_quotation(api: Api, body: dict[str, Any]) -> None:
    order = made(await api.post(ORDERS, **body))
    assert (order["price_basis"], order["quotation_id"]) == ("unquoted", None)
    assert float(order["lines_total"]) == 40
    assert float(order["total"]["amount"]) == 45
    assert order["number"].startswith("PO-")


async def test_says_whose_it_is_once(
    api: Api, body: dict[str, Any], rfq_id: uuid.UUID, office: PurchasingOffice
) -> None:
    assert field_errors(await api.post(ORDERS)) == {
        (name, "required")
        for name in ("purchase_request_id", "supplier_id", "currency_code", "lines")
    }
    both = await api.post(ORDERS, **body, rfq_id=str(rfq_id))
    assert field_errors(both) == {
        (name, "invalid_choice") for name in ("purchase_request_id", "supplier_id", "currency_code")
    }
    unknown = await api.post(ORDERS, rfq_id=str(uuid.uuid7()))
    assert field_errors(unknown) == {("rfq_id", "invalid_reference")}
    body["lines"][0].pop("unit_price")
    unpriced = await api.post(ORDERS, **body)
    assert field_errors(unpriced) == {("lines.0.unit_price", "required")}
    asker = (await office.person()).user_id
    body["purchase_request_id"] = str(await office.request(asker, (3, 10)))
    waiting = await api.post(ORDERS, **body)
    assert error_code(waiting) == (409, "procurement.request_not_approved")


async def test_nothing_is_ordered_from_a_request_whose_quotation_isnt_selected(
    api: Api, office: PurchasingOffice, request_id: uuid.UUID, supplier_id: uuid.UUID
) -> None:
    rfq_id = await office.rfq(request_id, supplier_id)
    response = await api.post(ORDERS, rfq_id=str(rfq_id))
    assert error_code(response) == (409, "procurement.quotation_not_selected")


async def test_never_orders_more_than_was_approved(api: Api, body: dict[str, Any]) -> None:
    order = made(await api.post(ORDERS, **body))
    body["lines"] = [body["lines"][1] | {"quantity": "6.5"}]
    over = await api.post(ORDERS, **body)
    assert error_code(over) == (409, "procurement.quantity_exceeded")
    [detail] = over.json()["error"]["details"]
    assert (detail["field"], float(detail["params"]["left"])) == ("lines.0.quantity", 6)
    body["lines"][0]["quantity"] = "6"
    made(await api.post(ORDERS, **body))
    # Its own quantity isn't counted against it, and a deleted order's isn't either.
    url = f"{ORDERS}/{order['id']}"
    line = {**body["lines"][0], "quantity": "4"}
    fewer = made(await api.patch(url, version=order["version"], lines=[line]))
    more = await api.patch(url, version=fewer["version"], lines=[line | {"quantity": "5"}])
    assert error_code(more) == (409, "procurement.quantity_exceeded")
    assert (await api.delete(url)).status_code == 204
    made(await api.post(ORDERS, **(body | {"lines": [line]})))


async def test_a_line_is_the_requests_and_named_once(
    api: Api, office: PurchasingOffice, body: dict[str, Any]
) -> None:
    first = body["lines"][0]
    twice = await api.post(ORDERS, **(body | {"lines": [first, first]}))
    assert field_errors(twice) == {("lines.1.request_line_id", "not_unique")}
    other_id = await office.request((await office.person()).user_id, status="approved")
    [line_id] = await office.request_line_ids(other_id)
    strange = first | {"request_line_id": str(line_id)}
    refused = await api.post(ORDERS, **(body | {"lines": [strange]}))
    assert field_errors(refused) == {("lines.0.request_line_id", "invalid_reference")}


async def test_its_supplier_contact_and_warehouse_are_usable(
    api: Api, office: PurchasingOffice, body: dict[str, Any], supplier_id: uuid.UUID
) -> None:
    contact = str(await office.contact(await office.supplier()))
    gone = str(await office.contact(supplier_id, active=False))
    for named, code in ((contact, "invalid_reference"), (gone, "inactive_reference")):
        response = await api.post(ORDERS, **(body | {"contact_id": named}))
        assert field_errors(response) == {("contact_id", code)}
    nowhere = await api.post(ORDERS, **(body | {"warehouse_id": str(uuid.uuid7())}))
    assert field_errors(nowhere) == {("warehouse_id", "invalid_reference")}
    idle = str(await office.supplier(status="inactive"))
    refused = await api.post(ORDERS, **(body | {"supplier_id": idle}))
    assert field_errors(refused) == {("supplier_id", "inactive_reference")}


async def test_is_sent_and_then_only_its_delivery_changes(
    api: Api,
    office: PurchasingOffice,
    manager: Caller,
    request_id: uuid.UUID,
    body: dict[str, Any],
) -> None:
    order_id = await _approved(office, manager, request_id, (1, "10"))
    url = f"{ORDERS}/{order_id}"
    sent = made(await api.post(f"{url}/actions/send", version=1))
    assert (sent["status"], sent["sent_at"] is not None) == ("sent", True)
    tracked = {"tracking_reference": "SYN-1", "expected_on": "2026-03-01"}
    moved = made(await api.patch(url, version=sent["version"], **tracked))
    assert (moved["tracking_reference"], moved["expected_on"]) == ("SYN-1", "2026-03-01")
    for values in ({"title": "x"}, {"delivery_cost": "1"}, {"lines": body["lines"]}):
        locked = await api.patch(url, version=moved["version"], **values)
        assert error_code(locked) == (409, "procurement.order_locked")
    assert error_code(await api.delete(url)) == (409, "procurement.order_locked")
    again = await api.post(f"{url}/actions/send", version=moved["version"])
    assert error_code(again) == (409, "invalid_state_transition")


async def test_a_change_keeps_what_was_approved_and_committed(
    api: Api, office: PurchasingOffice, manager: Caller, request_id: uuid.UUID
) -> None:
    order_id = await _approved(office, manager, request_id, (3, "10"), status="sent")
    url = f"{ORDERS}/{order_id}"
    [first, _] = await office.request_line_ids(request_id)
    draft = made(await api.post(f"{url}/actions/revise", version=1, reason="Fewer"))
    assert (draft["status"], draft["revision_no"], draft["approved_at"]) == ("draft", 2, None)
    line = {"request_line_id": str(first), "quantity": "1", "unit_price": "10"}
    changed = made(await api.patch(url, version=draft["version"], lines=[line]))
    assert float(changed["total"]["amount"]) == 10
    assert float(changed["committed"]["amount"]) == 30
    [kept] = changed["revisions"]
    assert (kept["revision_no"], kept["status"], kept["reason"]) == (1, "sent", "Fewer")
    assert float(kept["lines"][0]["quantity"]) == 3
    # The supplier may still deliver the 3 that were approved.
    values = {"purchase_request_id": str(request_id), "currency_code": "EGP"}
    values["supplier_id"] = changed["supplier"]["id"]
    over = await api.post(ORDERS, **values, lines=[line])
    assert error_code(over) == (409, "procurement.quantity_exceeded")
    # It was decided on, so it isn't deleted.
    assert error_code(await api.delete(url)) == (409, "procurement.order_locked")
    cancel = f"{url}/actions/cancel"
    dropped = made(await api.post(cancel, version=changed["version"], reason="Not needed"))
    assert (dropped["status"], dropped["committed"]) == ("cancelled", None)
    made(await api.post(ORDERS, **values, lines=[line]))


async def test_a_first_draft_is_deleted_and_not_cancelled(api: Api, body: dict[str, Any]) -> None:
    order = made(await api.post(ORDERS, **body))
    url = f"{ORDERS}/{order['id']}"
    refused = await api.post(f"{url}/actions/cancel", version=order["version"], reason="x")
    assert error_code(refused) == (409, "invalid_state_transition")
    assert (await api.delete(url)).status_code == 204
    assert error_code(await api.get(url)) == (404, "not_found")


async def test_what_is_ordered_holds_its_request_its_selection_and_its_supplier(
    api: Api, office: PurchasingOffice, request_id: uuid.UUID, rfq_id: uuid.UUID
) -> None:
    order = made(await api.post(ORDERS, rfq_id=str(rfq_id)))
    cancel = f"{REQUESTS}/{request_id}/actions/cancel"
    held = await api.post(cancel, version=1, reason="x")
    assert error_code(held) == (409, "procurement.already_ordered")
    version = (made(await api.get(f"{RFQS}/{rfq_id}")))["version"]
    choice = {"quotation_id": order["quotation_id"], "reason": "x", "version": version}
    select = f"{RFQS}/{rfq_id}/actions/select"
    assert error_code(await api.post(select, **choice)) == (409, "procurement.already_ordered")
    in_use = await api.delete(f"{SUPPLIERS}/{order['supplier']['id']}")
    assert error_code(in_use) == (409, "record_in_use")
    assert (await api.delete(f"{ORDERS}/{order['id']}")).status_code == 204
    made(await api.post(select, **choice))
    made(await api.post(cancel, version=1, reason="x"))


async def test_what_is_committed_by_currency(
    api: Api, office: PurchasingOffice, manager: Caller, request_id: uuid.UUID
) -> None:
    """Approved orders alone, until they are cancelled."""
    supplier_id = await office.approved_supplier()
    order_id = await _approved(office, manager, request_id, (1, "10"), supplier_id=supplier_id)
    await _approved(office, manager, request_id, (1, "4"), status="sent")
    await _approved(office, manager, request_id, (1, "2"), currency_code="USD")
    await office.order(request_id, supplier_id, manager.user_id, (1, "99"))

    async def sums(**params: str) -> dict[str, float]:
        items = made(await api.get(COMMITMENTS, **params))["items"]
        return {each["currency"]: float(each["amount"]) for each in items}

    assert await sums() == {"EGP": 14, "USD": 2}
    assert await sums(supplier_id=str(supplier_id)) == {"EGP": 10}
    department = str(office.staff.records.department_id)
    assert await sums(department_id=department) == {"EGP": 14, "USD": 2}
    assert await sums(source_id=str(uuid.uuid7())) == {}
    made(await api.post(f"{ORDERS}/{order_id}/actions/cancel", version=1, reason="x"))
    assert await sums() == {"EGP": 4, "USD": 2}


async def test_the_amounts_are_for_whoever_may_see_prices(
    client: httpx.AsyncClient,
    reader: Api,
    office: PurchasingOffice,
    manager: Caller,
    request_id: uuid.UUID,
) -> None:
    order_id = await _approved(office, manager, request_id, (3, "417.13"))
    url = f"{ORDERS}/{order_id}"
    seen = await reader.get(url)
    assert "417.13" not in seen.text
    order = made(seen)
    amounts = (order["total"], order["lines_total"], order["committed"], order["delivery_cost"])
    assert amounts == (None, None, None, None)
    assert (order["lines"][0]["unit_price"], order["lines"][0]["amount"]) == (None, None)
    assert (order["can_view_prices"], order["can_manage"]) == (False, False)
    [listed] = (await reader.get(ORDERS)).json()["items"]
    assert listed["total"] is None
    for code in (PRICES_VIEW, ORDERS_CREATE):
        buyer = Api(client, office.caller(await office.person(), VIEW, code))
        assert float(made(await buyer.get(url))["total"]["amount"]) == 1251.39
        [listed] = (await buyer.get(ORDERS)).json()["items"]
        assert float(listed["total"]["amount"]) == 1251.39


async def test_the_list_is_filtered_and_searched(
    api: Api, office: PurchasingOffice, manager: Caller, request_id: uuid.UUID
) -> None:
    approved = await _approved(office, manager, request_id, (1, "10"), title="Synthetic valves")
    supplier_id = await office.supplier()
    draft = await office.order(request_id, supplier_id, manager.user_id, (1, "1"))
    assert set(await api.ids(ORDERS)) == {str(approved), str(draft)}
    assert await api.ids(ORDERS, status="approved") == [str(approved)]
    assert await api.ids(ORDERS, supplier_id=str(supplier_id)) == [str(draft)]
    assert await api.ids(ORDERS, purchase_request_id=str(uuid.uuid7())) == []
    assert await api.ids(ORDERS, q="valves") == [str(approved)]
    found = made(await api.get("/api/v1/search", q="valves"))
    assert str(approved) in str(found)


async def test_its_documents_are_for_whoever_may_see_its_prices(
    client: httpx.AsyncClient, office: PurchasingOffice, manager: Caller, request_id: uuid.UUID
) -> None:
    order_id = await office.order(request_id, await office.supplier(), manager.user_id, (1, "1"))
    buyer = await office.person()
    api = Api(client, office.caller(buyer, VIEW, ORDERS_CREATE, "documents.view"))
    library = Library(office.session, office.staff, office.grants)
    document_id = str(await library.document(buyer, title="Synthetic order"))
    record = {"record_type": PURCHASE_ORDER, "record_id": str(order_id)}
    made(await api.post(LINKS, **record, document_id=document_id))
    assert error_code(await api.delete(f"{ORDERS}/{order_id}")) == (409, "record_in_use")
    reader = Api(client, office.caller(await office.person(), VIEW, "documents.view"))
    assert error_code(await reader.get(LINKS, **record)) == (404, "not_found")
    assert (await office.reload(PurchaseOrder, order_id)).status == "draft"
