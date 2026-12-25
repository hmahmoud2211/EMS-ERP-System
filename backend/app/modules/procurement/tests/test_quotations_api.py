"""What suppliers quote, their comparison, and the one selected (D-168)."""

import json
import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any

import httpx
import pytest
from sqlalchemy import select

from app.modules.finance.tests.support import Books
from app.modules.procurement.models import Rfq, Supplier
from app.modules.procurement.permissions import QUOTATIONS_COMPARE
from app.modules.procurement.tests.support import (
    QUOTATIONS,
    RFQS,
    SUPPLIERS,
    Api,
    PurchasingOffice,
    made,
)
from app.shared.models.audit import AuditEvent
from tests.support.api import error_code, field_errors


@pytest.fixture
async def suppliers(office: PurchasingOffice) -> tuple[uuid.UUID, uuid.UUID]:
    return await office.supplier(), await office.supplier()


@pytest.fixture
async def rfq_id(office: PurchasingOffice, suppliers: tuple[uuid.UUID, uuid.UUID]) -> uuid.UUID:
    """Sent to two suppliers, for 10 of one thing and 2 of another."""
    asker = await office.person()
    request_id = await office.request(asker.user_id, (10, 2), status="approved")
    return await office.rfq(request_id, *suppliers)


@pytest.fixture
async def body(
    office: PurchasingOffice, rfq_id: uuid.UUID, suppliers: tuple[uuid.UUID, uuid.UUID]
) -> dict[str, Any]:
    first, second = await office.rfq_line_ids(rfq_id)
    return {
        "rfq_id": str(rfq_id),
        "supplier_id": str(suppliers[0]),
        "received_on": "2026-01-05",
        "currency_code": "EGP",
        "delivery_cost": "25.50",
        "lines": [
            {"rfq_line_id": str(first), "unit_price": "4.25", "note": "Another make"},
            {"rfq_line_id": str(second), "unit_price": "100"},
        ],
    }


async def test_a_quotation_is_written_down_and_corrected(
    api: Api, body: dict[str, Any], rfq_id: uuid.UUID
) -> None:
    quotation = made(await api.post(QUOTATIONS, **body, reference="Q-17", lead_time_days=14))
    assert quotation["total"] == {"amount": "268.0000", "currency": "EGP"}
    assert [each["amount"] for each in quotation["lines"]] == ["42.5000", "200.0000"]
    assert quotation["lines"][0]["note"] == "Another make"
    url = f"{QUOTATIONS}/{quotation['id']}"
    assert made(await api.get(url)) == quotation
    twice = await api.post(QUOTATIONS, **body)
    assert error_code(twice) == (409, "procurement.quotation_exists")
    cheaper = made(await api.patch(url, version=quotation["version"], delivery_cost="0"))
    assert (cheaper["total"]["amount"], len(cheaper["lines"])) == ("242.5000", 2)
    fewer = made(await api.patch(url, version=cheaper["version"], lines=body["lines"][:1]))
    assert (fewer["total"]["amount"], len(fewer["lines"])) == ("42.5000", 1)
    stale = await api.patch(url, version=1, notes="Stale")
    assert error_code(stale) == (409, "version_conflict")
    assert await api.ids(QUOTATIONS, rfq_id=str(rfq_id)) == [quotation["id"]]
    assert (await api.delete(url)).status_code == 204
    assert await api.ids(QUOTATIONS, rfq_id=str(rfq_id)) == []


async def test_what_a_quotation_says(
    api: Api, body: dict[str, Any], office: PurchasingOffice, elsewhere: PurchasingOffice
) -> None:
    async def refused(**values: Any) -> set[tuple[str, str]]:
        response = await api.post(QUOTATIONS, **(body | values))
        assert response.status_code == 422, response.text
        return field_errors(response)

    unknown, line = "invalid_reference", body["lines"][0]
    assert await refused(rfq_id=str(uuid.uuid7())) == {("rfq_id", unknown)}
    assert await refused(supplier_id=str(await office.supplier())) == {("supplier_id", unknown)}
    assert await refused(supplier_id=str(await elsewhere.supplier())) == {("supplier_id", unknown)}
    assert await refused(currency_code="ZZZ") == {("currency_code", unknown)}
    assert await refused(lines=[line, line]) == {("lines.1.rfq_line_id", "not_unique")}
    stranger = line | {"rfq_line_id": str(uuid.uuid7())}
    assert await refused(lines=[stranger]) == {("lines.0.rfq_line_id", unknown)}
    assert await refused(lines=[line | {"unit_price": "-1"}]) == {
        ("lines.0.unit_price", "out_of_range")
    }
    ahead = (datetime.now(UTC) + timedelta(days=3)).date().isoformat()
    assert await refused(received_on=ahead) == {("received_on", "out_of_range")}
    assert await refused(valid_until="2026-01-04") == {("valid_until", "out_of_range")}


async def test_a_total_beyond_what_can_be_kept_is_refused(
    api: Api, office: PurchasingOffice, suppliers: tuple[uuid.UUID, uuid.UUID]
) -> None:
    asker = await office.person()
    request_id = await office.request(asker.user_id, (1_000_000_000,), status="approved")
    rfq_id = await office.rfq(request_id, suppliers[0])
    [line_id] = await office.rfq_line_ids(rfq_id)
    response = await api.post(
        QUOTATIONS,
        rfq_id=str(rfq_id),
        supplier_id=str(suppliers[0]),
        received_on="2026-01-05",
        currency_code="EGP",
        lines=[{"rfq_line_id": str(line_id), "unit_price": "1000000000000"}],
    )
    assert field_errors(response) == {("lines", "out_of_range")}


async def test_quotations_side_by_side(
    api: Api,
    office: PurchasingOffice,
    rfq_id: uuid.UUID,
    suppliers: tuple[uuid.UUID, uuid.UUID],
) -> None:
    first, second = suppliers
    rfq = await office.reload(Rfq, rfq_id)
    rfq.respond_by = datetime(2026, 1, 10, tzinfo=UTC).date()
    await office.session.commit()
    await office.evaluation(second)
    late = datetime(2026, 1, 11, tzinfo=UTC).date()
    cheap = await office.quotation(rfq_id, first, "4", "90", received_on=late, valid_until=late)
    dear = await office.quotation(
        rfq_id, second, "5", "80", delivery_cost=Decimal(40), lead_time_days=7
    )
    comparison = made(await api.get(f"{RFQS}/{rfq_id}/comparison"))
    assert comparison["currency_code"] == "EGP"
    assert len(comparison["lines"]) == 2
    one, other = comparison["quotations"]
    assert (one["id"], other["id"]) == (str(cheap), str(dear))
    assert (one["compared_total"], other["compared_total"]) == ("220.0000", "250.0000")
    assert (one["is_lowest"], other["is_lowest"]) == (True, False)
    assert [each["is_lowest"] for each in one["lines"]] == [True, False]
    assert [each["is_lowest"] for each in other["lines"]] == [False, True]
    assert (one["is_late"], one["is_expired"]) == (True, True)
    assert (other["is_late"], other["is_expired"]) == (False, False)
    assert (one["performance"], other["performance"]) == (None, "4.0")
    assert other["lead_time_days"] == 7
    assert comparison["selection"] is None


async def test_compares_currencies_at_the_days_rate_and_guesses_none(
    api: Api,
    office: PurchasingOffice,
    rfq_id: uuid.UUID,
    suppliers: tuple[uuid.UUID, uuid.UUID],
) -> None:
    await office.quotation(rfq_id, suppliers[0], "4", "90")
    await office.quotation(rfq_id, suppliers[1], "0.1", "1", currency_code="USD")
    url = f"{RFQS}/{rfq_id}/comparison"
    unknown = made(await api.get(url))
    assert unknown["currencies_without_rate"] == ["USD"]
    assert [each["compared_total"] for each in unknown["quotations"]] == ["220.0000", None]
    assert not any(each["is_lowest"] for each in unknown["quotations"])
    staff = office.staff
    books = Books(office.session, staff.records, office.grants, staff.factories)
    await books.rate("USD", "50", datetime.now(UTC).date())
    known = made(await api.get(url))
    assert (known["currency_code"], known["currencies_without_rate"]) == ("EGP", [])
    assert [each["compared_total"] for each in known["quotations"]] == ["220.0000", "150.0000"]
    assert [each["is_lowest"] for each in known["quotations"]] == [False, True]


async def test_one_currency_needs_no_rate(
    api: Api, office: PurchasingOffice, rfq_id: uuid.UUID, suppliers: tuple[uuid.UUID, uuid.UUID]
) -> None:
    for supplier_id, price in zip(suppliers, ("1", "2"), strict=True):
        await office.quotation(rfq_id, supplier_id, price, price, currency_code="USD")
    comparison = made(await api.get(f"{RFQS}/{rfq_id}/comparison"))
    assert (comparison["currency_code"], comparison["currencies_without_rate"]) == ("USD", [])
    assert [each["is_lowest"] for each in comparison["quotations"]] == [True, False]


async def test_one_is_selected_with_who_and_why(
    api: Api,
    reader: Api,
    office: PurchasingOffice,
    rfq_id: uuid.UUID,
    suppliers: tuple[uuid.UUID, uuid.UUID],
    manager_id: str,
) -> None:
    await office.quotation(rfq_id, suppliers[0], "4", "90")
    dearer = await office.quotation(rfq_id, suppliers[1], "5", "95")
    url, body = f"{RFQS}/{rfq_id}", {"version": 1, "quotation_id": str(dearer)}
    no_reason = await api.post(f"{url}/actions/select", **body)
    assert field_errors(no_reason) == {("reason", "required")}
    closed = made(await api.post(f"{url}/actions/select", **body, reason="Delivers at 7.77"))
    assert closed["status"] == "closed"
    assert closed["selection"]["supplier"]["id"] == str(suppliers[1])
    assert closed["selection"]["selected_by"]["id"] == manager_id
    comparison = made(await api.get(f"{url}/comparison"))
    assert comparison["selection_reason"] == "Delivers at 7.77"
    # Whoever sees the purchase request sees who was selected, and not the prices nor why.
    seen = await reader.get(url)
    assert made(seen)["selection"]["supplier"]["id"] == str(suppliers[1])
    assert "7.77" not in seen.text
    events = select(AuditEvent).where(
        AuditEvent.action == "procurement.supplier_selected", AuditEvent.entity_id == rfq_id
    )
    [event] = (await office.session.execute(events)).scalars().all()
    assert event.details is not None
    assert event.details["quotation_id"] == str(dearer)
    locked = await api.patch(f"{QUOTATIONS}/{dearer}", version=1, delivery_cost="1")
    assert error_code(locked) == (409, "procurement.rfq_locked")
    assert error_code(await api.delete(f"{QUOTATIONS}/{dearer}")) == (
        *(409, "procurement.rfq_locked"),
    )


async def test_another_is_selected_in_place_of_the_first(
    api: Api,
    other: Api,
    office: PurchasingOffice,
    rfq_id: uuid.UUID,
    suppliers: tuple[uuid.UUID, uuid.UUID],
) -> None:
    first = str(await office.quotation(rfq_id, suppliers[0], "4", "90"))
    second = str(await office.quotation(rfq_id, suppliers[1], "5", "95"))
    url = f"{RFQS}/{rfq_id}/actions/select"
    closed = made(await api.post(url, version=1, quotation_id=first, reason="The lowest"))
    again = made(
        await other.post(url, version=closed["version"], quotation_id=second, reason="Withdrew")
    )
    assert again["status"] == "closed"
    assert again["selection"]["quotation_id"] == second
    assert again["selection"]["selected_by"]["id"] == str(other.caller.user_id)
    events = select(AuditEvent).where(
        AuditEvent.action == "procurement.supplier_selected", AuditEvent.entity_id == rfq_id
    )
    recorded = (await office.session.execute(events)).scalars().all()
    assert {(each.details or {})["quotation_id"] for each in recorded} == {first, second}


async def test_which_quotation_may_be_selected(
    api: Api,
    office: PurchasingOffice,
    rfq_id: uuid.UUID,
    suppliers: tuple[uuid.UUID, uuid.UUID],
) -> None:
    url = f"{RFQS}/{rfq_id}/actions/select"
    yesterday = (datetime.now(UTC) - timedelta(days=1)).date()
    expired = await office.quotation(rfq_id, suppliers[0], "4", "90", valid_until=yesterday)
    good = await office.quotation(rfq_id, suppliers[1], "5", "95")

    async def refused(quotation_id: uuid.UUID) -> httpx.Response:
        return await api.post(url, version=1, quotation_id=str(quotation_id), reason="x")

    assert error_code(await refused(expired)) == (409, "procurement.quotation_expired")
    purchase_request_id = (await office.reload(Rfq, rfq_id)).purchase_request_id
    another = await office.rfq(purchase_request_id, suppliers[0])
    of_another = await office.quotation(another, suppliers[0], "1", "1")
    assert field_errors(await refused(of_another)) == {("quotation_id", "invalid_reference")}
    supplier = await office.reload(Supplier, suppliers[1])
    supplier.status = "inactive"
    await office.session.commit()
    assert error_code(await refused(good)) == (409, "procurement.supplier_inactive")


async def test_a_quotation_written_down_since_makes_the_comparison_out_of_date(
    api: Api, office: PurchasingOffice, rfq_id: uuid.UUID, body: dict[str, Any], suppliers: Any
) -> None:
    known = await office.quotation(rfq_id, suppliers[1], "5", "95")
    compared = made(await api.get(f"{RFQS}/{rfq_id}/comparison"))
    made(await api.post(QUOTATIONS, **body))
    choice = {"quotation_id": str(known), "reason": "x"}
    url = f"{RFQS}/{rfq_id}/actions/select"
    stale = await api.post(url, version=compared["version"], **choice)
    assert error_code(stale) == (409, "version_conflict")
    fresh = made(await api.get(f"{RFQS}/{rfq_id}/comparison"))
    made(await api.post(url, version=fresh["version"], **choice))


async def test_quoted_prices_are_confidential(
    api: Api,
    reader: Api,
    client: httpx.AsyncClient,
    office: PurchasingOffice,
    rfq_id: uuid.UUID,
    body: dict[str, Any],
) -> None:
    body["lines"][0]["unit_price"], body["delivery_cost"] = "417.13", "518.24"
    quotation = made(await api.post(QUOTATIONS, **body))
    urls = (QUOTATIONS, f"{QUOTATIONS}/{quotation['id']}", f"{RFQS}/{rfq_id}/comparison")
    chooser = Api(client, office.caller(await office.person(), QUOTATIONS_COMPARE))
    for url in urls:
        assert error_code(await reader.get(url)) == (403, "permission_denied")
        assert error_code(await chooser.get(url)) == (403, "permission_denied")
    seen = (await reader.get(f"{RFQS}/{rfq_id}")).text
    selected = await chooser.post(
        f"{RFQS}/{rfq_id}/actions/select",
        version=2,
        quotation_id=quotation["id"],
        reason="x",
    )
    made(selected)
    made(await reader.get(f"{SUPPLIERS}/{body['supplier_id']}"))
    statement = select(AuditEvent).where(AuditEvent.organization_id == office.organization_id)
    events = (await office.session.execute(statement)).scalars().all()
    recorded = json.dumps([[event.changes, event.details] for event in events], default=str)
    assert "procurement.supplier_quotation_line" in {event.entity_type for event in events}
    for amount in ("417.13", "518.24", quotation["total"]["amount"]):
        for text in (seen, selected.text, recorded):
            assert amount not in text
