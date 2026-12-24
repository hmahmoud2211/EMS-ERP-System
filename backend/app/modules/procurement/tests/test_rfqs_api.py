"""Requests for quotation over the API (D-168): what is asked for, whom, and when it changes."""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pytest

from app.modules.documents.tests.support import Library
from app.modules.procurement.models import (
    RFQ,
    SUPPLIER_QUOTATION,
    PurchaseRequest,
    PurchaseRequestLine,
)
from app.modules.procurement.permissions import PRICES_VIEW, RFQS_MANAGE, VIEW
from app.modules.procurement.tests.support import (
    QUOTATIONS,
    REQUESTS,
    RFQS,
    Api,
    PurchasingOffice,
    made,
)
from app.shared.services.scope import DataScope
from tests.support.api import error_code, field_errors

LINKS = "/api/v1/document-links"


@pytest.fixture
async def request_id(office: PurchasingOffice) -> uuid.UUID:
    """Approved, with two lines."""
    asker = await office.person()
    return await office.request(asker.user_id, (10, 2), status="approved", title="Synthetic wiring")


async def test_asks_suppliers_for_an_approved_requests_lines(
    api: Api, office: PurchasingOffice, request_id: uuid.UUID
) -> None:
    supplier_id, second_id = await office.supplier(), await office.supplier()
    contact_id = await office.contact(supplier_id, name="Synthetic seller")
    suppliers = [
        {"supplier_id": str(supplier_id), "contact_id": str(contact_id)},
        {"supplier_id": str(second_id)},
    ]
    body = {"purchase_request_id": str(request_id), "suppliers": suppliers}
    rfq = made(await api.post(RFQS, **body, notes="Deliver to the main store"))
    assert rfq["number"].startswith("RFQ-")
    assert (rfq["status"], rfq["title"]) == ("draft", "Synthetic wiring")
    assert rfq["purchase_request"]["id"] == str(request_id)
    assert [each["quantity"] for each in rfq["lines"]] == ["10.0000", "2.0000"]
    assert [each["supplier"]["id"] for each in rfq["suppliers"]] == [
        str(supplier_id),
        str(second_id),
    ]
    assert rfq["suppliers"][0]["contact"] == {"id": str(contact_id), "name": "Synthetic seller"}
    assert {each["response"] for each in rfq["suppliers"]} == {"waiting"}
    assert (rfq["supplier_count"], rfq["quotation_count"]) == (2, 0)
    assert made(await api.get(f"{RFQS}/{rfq['id']}")) == rfq
    sent = made(await api.post(f"{RFQS}/{rfq['id']}/actions/send", version=rfq["version"]))
    assert sent["status"] == "sent"
    assert sent["sent_at"] is not None
    again = await api.post(f"{RFQS}/{rfq['id']}/actions/send", version=sent["version"])
    assert error_code(again) == (409, "invalid_state_transition")


async def test_the_price_that_was_expected_is_not_repeated(
    api: Api, office: PurchasingOffice, request_id: uuid.UUID
) -> None:
    line = await office.session.scalar(
        PurchaseRequestLine.__table__.select()
        .with_only_columns(PurchaseRequestLine.id)
        .where(PurchaseRequestLine.purchase_request_id == request_id)
        .limit(1)
    )
    assert line is not None
    (await office.reload(PurchaseRequestLine, line)).estimated_unit_price = 731  # type: ignore[assignment]
    await office.session.commit()
    response = await api.post(RFQS, purchase_request_id=str(request_id))
    assert "731" not in response.text.replace(str(made(response)["id"]), "")
    assert "estimated" not in response.text


@pytest.mark.parametrize("status", ["draft", "in_review", "rejected", "cancelled"])
async def test_only_an_approved_request_is_quoted_for(
    api: Api, office: PurchasingOffice, status: str
) -> None:
    asker = await office.person()
    extra: dict[str, Any] = {}
    if status == "cancelled":
        extra = {"cancelled_at": datetime.now(UTC), "cancel_reason": "Synthetic"}
    request_id = await office.request(asker.user_id, status=status, **extra)
    refused = await api.post(RFQS, purchase_request_id=str(request_id))
    assert error_code(refused) == (409, "procurement.request_not_approved")


async def test_asks_for_some_of_the_lines(
    api: Api, office: PurchasingOffice, request_id: uuid.UUID, elsewhere: PurchasingOffice
) -> None:
    rfq = made(await api.post(RFQS, purchase_request_id=str(request_id)))
    first, second = [each["request_line_id"] for each in rfq["lines"]]
    url = f"{RFQS}/{rfq['id']}"
    fewer = made(await api.patch(url, version=rfq["version"], request_line_ids=[second]))
    assert [each["request_line_id"] for each in fewer["lines"]] == [second]
    assert fewer["version"] > rfq["version"]
    version = fewer["version"]
    twice = await api.patch(url, version=version, request_line_ids=[first, first])
    assert field_errors(twice) == {("request_line_ids.1", "not_unique")}
    unknown = await api.patch(url, version=version, request_line_ids=[str(uuid.uuid7())])
    assert field_errors(unknown) == {("request_line_ids.0", "invalid_reference")}
    theirs = await elsewhere.request((await elsewhere.person()).user_id, status="approved")
    refused = await api.post(RFQS, purchase_request_id=str(theirs))
    assert field_errors(refused) == {("purchase_request_id", "invalid_reference")}


async def test_whom_it_may_ask(
    api: Api, office: PurchasingOffice, elsewhere: PurchasingOffice, request_id: uuid.UUID
) -> None:
    supplier_id = await office.supplier()

    async def refused(*suppliers: dict[str, uuid.UUID]) -> httpx.Response:
        named = [{name: str(value) for name, value in each.items()} for each in suppliers]
        return await api.post(RFQS, purchase_request_id=str(request_id), suppliers=named)

    idle, theirs = await office.supplier(status="inactive"), await elsewhere.supplier()
    response = await refused({"supplier_id": idle}, {"supplier_id": theirs})
    assert field_errors(response) == {
        ("suppliers.0.supplier_id", "inactive_reference"),
        ("suppliers.1.supplier_id", "invalid_reference"),
    }
    response = await refused({"supplier_id": supplier_id}, {"supplier_id": supplier_id})
    assert field_errors(response) == {("suppliers.1.supplier_id", "not_unique")}
    anothers = await office.contact(await office.supplier())
    response = await refused({"supplier_id": supplier_id, "contact_id": anothers})
    assert field_errors(response) == {("suppliers.0.contact_id", "invalid_reference")}
    gone = await office.contact(supplier_id, active=False)
    response = await refused({"supplier_id": supplier_id, "contact_id": gone})
    assert field_errors(response) == {("suppliers.0.contact_id", "inactive_reference")}
    struck = await office.supplier(
        approval_status="refused",
        approval_decided_at=datetime.now(UTC),
        approval_decided_by_id=(await office.person()).user_id,
        approval_note="Synthetic",
    )
    response = await refused({"supplier_id": struck})
    assert error_code(response) == (409, "procurement.supplier_refused")


async def test_is_not_sent_to_nobody_nor_too_late(
    api: Api, office: PurchasingOffice, request_id: uuid.UUID
) -> None:
    rfq = made(await api.post(RFQS, purchase_request_id=str(request_id)))
    url = f"{RFQS}/{rfq['id']}"
    alone = await api.post(f"{url}/actions/send", version=rfq["version"])
    assert error_code(alone) == (409, "procurement.rfq_without_suppliers")
    asked = made(await api.post(f"{url}/suppliers", supplier_id=str(await office.supplier())))
    past = made(await api.patch(url, version=asked["version"], respond_by="2026-01-01"))
    late = await api.post(f"{url}/actions/send", version=past["version"])
    assert field_errors(late) == {("respond_by", "out_of_range")}


async def test_suppliers_are_added_until_one_is_selected_and_removed_from_a_draft(
    api: Api, office: PurchasingOffice, request_id: uuid.UUID, manager_id: str
) -> None:
    first, second = await office.supplier(), await office.supplier()
    draft = await office.rfq(request_id, first, status="draft")
    url = f"{RFQS}/{draft}"
    again = await api.post(f"{url}/suppliers", supplier_id=str(first))
    assert error_code(again) == (409, "procurement.supplier_asked")
    both = made(await api.post(f"{url}/suppliers", supplier_id=str(second)))
    assert (await api.delete(f"{url}/suppliers/{both['suppliers'][0]['id']}")).status_code == 204
    left = made(await api.get(url))
    assert [each["supplier"]["id"] for each in left["suppliers"]] == [str(second)]

    sent = await office.rfq(request_id, first)
    url = f"{RFQS}/{sent}"
    asked = made(await api.post(f"{url}/suppliers", supplier_id=str(second)))
    kept = await api.delete(f"{url}/suppliers/{asked['suppliers'][0]['id']}")
    assert error_code(kept) == (409, "procurement.rfq_locked")
    quotation_id = await office.quotation(sent, first, "1", "1")
    await office.selection(sent, quotation_id, uuid.UUID(manager_id))
    closed = await api.post(f"{url}/suppliers", supplier_id=str(await office.supplier()))
    assert error_code(closed) == (409, "procurement.rfq_locked")


async def test_a_supplier_declines_and_may_quote_after_all(
    api: Api, office: PurchasingOffice, request_id: uuid.UUID
) -> None:
    supplier_id = await office.supplier()
    rfq_id = await office.rfq(request_id, supplier_id)
    url = f"{RFQS}/{rfq_id}"
    [asked] = made(await api.get(url))["suppliers"]
    decline = f"{url}/suppliers/{asked['id']}/actions/decline"
    [declined] = made(await api.post(decline, note="Out of stock"))["suppliers"]
    assert (declined["response"], declined["decline_note"]) == ("declined", "Out of stock")
    line_ids = await office.rfq_line_ids(rfq_id)
    made(
        await api.post(
            QUOTATIONS,
            rfq_id=str(rfq_id),
            supplier_id=str(supplier_id),
            received_on="2026-01-05",
            currency_code="EGP",
            lines=[{"rfq_line_id": str(line_ids[0]), "unit_price": "4"}],
        )
    )
    [quoted] = made(await api.get(url))["suppliers"]
    assert (quoted["response"], quoted["declined_at"], quoted["decline_note"]) == (
        *("quoted", None),
        None,
    )
    refused = await api.post(decline)
    assert error_code(refused) == (409, "procurement.quotation_exists")


async def test_once_sent_only_the_last_day_to_answer_changes(
    api: Api, office: PurchasingOffice, request_id: uuid.UUID
) -> None:
    rfq_id = await office.rfq(request_id, await office.supplier())
    url = f"{RFQS}/{rfq_id}"
    later = (datetime.now(UTC) + timedelta(days=9)).date().isoformat()
    extended = made(await api.patch(url, version=1, respond_by=later))
    assert extended["respond_by"] == later
    for changes in ({"title": "Changed"}, {"notes": None}, {"respond_by": later, "title": "x"}):
        changed = await api.patch(url, version=extended["version"], **changes)
        assert error_code(changed) == (409, "procurement.rfq_locked")
    assert error_code(await api.delete(url)) == (409, "procurement.rfq_locked")
    cancelled = made(
        await api.post(f"{url}/actions/cancel", version=extended["version"], reason="Not needed")
    )
    assert (cancelled["status"], cancelled["cancel_reason"]) == ("cancelled", "Not needed")
    after = await api.patch(url, version=cancelled["version"], respond_by=later)
    assert error_code(after) == (409, "procurement.rfq_locked")


async def test_a_cancelled_request_is_asked_for_no_more(
    api: Api, office: PurchasingOffice, request_id: uuid.UUID
) -> None:
    supplier_id = await office.supplier()
    draft = await office.rfq(request_id, supplier_id, status="draft")
    sent = await office.rfq(request_id, supplier_id)
    quotation_id = await office.quotation(sent, supplier_id, "1", "1")
    cancel = f"{REQUESTS}/{request_id}/actions/cancel"
    made(await api.post(cancel, version=1, reason="Not needed"))
    assert (await office.reload(PurchaseRequest, request_id)).status == "cancelled"
    refused = (409, "procurement.request_not_approved")
    assert error_code(await api.post(f"{RFQS}/{draft}/actions/send", version=1)) == refused
    selected = await api.post(
        f"{RFQS}/{sent}/actions/select",
        version=1,
        quotation_id=str(quotation_id),
        reason="x",
    )
    assert error_code(selected) == refused
    made(await api.post(f"{RFQS}/{sent}/actions/cancel", version=1, reason="Not needed"))


async def test_is_seen_by_whoever_sees_the_purchase_request(
    client: httpx.AsyncClient, office: PurchasingOffice
) -> None:
    engineer, stranger = await office.person(), await office.person()
    supplier_id = await office.supplier()
    mine = await office.request(engineer.user_id, status="approved")
    theirs = await office.request(stranger.user_id, status="approved")
    seen = await office.rfq(mine, supplier_id, title="Synthetic gaskets")
    hidden = await office.rfq(theirs, supplier_id, title="Synthetic gaskets too")
    api = Api(client, office.caller(engineer, VIEW, scope=DataScope.OWN))
    assert await api.ids(RFQS) == [str(seen)]
    rfq = made(await api.get(f"{RFQS}/{seen}"))
    assert (rfq["can_manage"], rfq["can_view_prices"], rfq["can_select"]) == (False, False, False)
    assert error_code(await api.get(f"{RFQS}/{hidden}")) == (404, "not_found")
    found = await api.get("/api/v1/search", q="gaskets")
    assert str(seen) in found.text
    assert str(hidden) not in found.text


async def test_the_list_is_filtered_and_searched(
    api: Api, office: PurchasingOffice, request_id: uuid.UUID
) -> None:
    supplier_id = await office.supplier()
    draft = await office.rfq(request_id, status="draft", title="Synthetic valves")
    sent = await office.rfq(request_id, supplier_id)
    await office.quotation(sent, supplier_id, "1", "1")
    response = await api.get(RFQS)
    listed = {each["id"]: each for each in response.json()["items"]}
    assert (listed[str(sent)]["supplier_count"], listed[str(sent)]["quotation_count"]) == (*(1, 1),)
    assert await api.ids(RFQS, status="sent") == [str(sent)]
    assert await api.ids(RFQS, q="valves") == [str(draft)]
    assert await api.ids(RFQS, purchase_request_id=str(uuid.uuid7())) == []


async def test_a_quotations_documents_are_for_whoever_may_see_its_prices(
    client: httpx.AsyncClient, office: PurchasingOffice, request_id: uuid.UUID
) -> None:
    supplier_id = await office.supplier()
    rfq_id = await office.rfq(request_id, supplier_id)
    quotation_id = await office.quotation(rfq_id, supplier_id, "1", "1")
    buyer = await office.person()
    api = Api(client, office.caller(buyer, VIEW, PRICES_VIEW, RFQS_MANAGE, "documents.view"))
    library = Library(office.session, office.staff, office.grants)
    document_id = str(await library.document(buyer, title="Synthetic offer"))
    for record_type, record_id in ((RFQ, rfq_id), (SUPPLIER_QUOTATION, quotation_id)):
        body = {"record_type": record_type, "record_id": str(record_id)}
        made(await api.post(LINKS, **body, document_id=document_id))
    kept = await api.delete(f"{QUOTATIONS}/{quotation_id}")
    assert error_code(kept) == (409, "record_in_use")
    reader = Api(client, office.caller(await office.person(), VIEW, "documents.view"))
    on_rfq = await reader.get(LINKS, record_type=RFQ, record_id=str(rfq_id))
    assert on_rfq.status_code == 200, on_rfq.text
    on_quotation = {"record_type": SUPPLIER_QUOTATION, "record_id": str(quotation_id)}
    assert error_code(await reader.get(LINKS, **on_quotation)) == (404, "not_found")
