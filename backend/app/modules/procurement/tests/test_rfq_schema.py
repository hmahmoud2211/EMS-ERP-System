"""Database rules of requests for quotation, quotations, and selections (DATABASE_SCHEMA §19,
D-168)."""

import uuid
from datetime import UTC, date, datetime
from typing import Any

import pytest

from app.modules.procurement.models import (
    Rfq,
    RfqLine,
    RfqSupplier,
    SupplierQuotation,
    SupplierQuotationLine,
    SupplierSelection,
)
from app.modules.procurement.tests.support import PurchasingOffice
from tests.support.constraints import violated_constraint

NOW = datetime(2026, 1, 1, tzinfo=UTC)


@pytest.fixture
async def request_id(office: PurchasingOffice) -> uuid.UUID:
    return await office.request((await office.person()).user_id, status="approved")


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"number": "RFQ-TAKEN"}, "uq_rfqs_organization_id_number"),
        ({"status": "sent"}, "ck_rfqs_sent_has_time"),
        ({"status": "closed", "sent_at": NOW}, "ck_rfqs_closed_has_time"),
        (
            {"status": "cancelled", "sent_at": NOW, "cancelled_at": NOW},
            "ck_rfqs_cancelled_has_a_reason",
        ),
        ({"notes": "x" * 4001}, "ck_rfqs_notes_length"),
    ],
)
async def test_rfq_rules(
    office: PurchasingOffice, request_id: uuid.UUID, values: dict[str, Any], constraint: str
) -> None:
    await office.rfq(request_id, number="RFQ-TAKEN")
    defaults = {"number": "RFQ-NEW", "title": "Synthetic", "purchase_request_id": request_id}
    record = Rfq(**office.ids(), **(defaults | values))
    assert await violated_constraint(office.session, record) == constraint


async def test_a_line_and_a_supplier_are_there_once_and_a_contact_is_the_suppliers(
    office: PurchasingOffice, request_id: uuid.UUID
) -> None:
    supplier_id, other_id = await office.supplier(), await office.supplier()
    rfq_id = await office.rfq(request_id, supplier_id)
    [line_id] = await office.rfq_line_ids(rfq_id)
    line = await office.reload(RfqLine, line_id)
    again: list[tuple[Any, str]] = [
        (
            RfqLine(
                **office.ids(),
                rfq_id=rfq_id,
                purchase_request_line_id=line.purchase_request_line_id,
            ),
            "uq_rfq_lines_rfq_id_purchase_request_line_id",
        ),
        (
            RfqSupplier(**office.ids(), rfq_id=rfq_id, supplier_id=supplier_id),
            "uq_rfq_suppliers_organization_id_rfq_id_supplier_id",
        ),
        (
            RfqSupplier(
                **office.ids(),
                rfq_id=rfq_id,
                supplier_id=other_id,
                contact_id=await office.contact(supplier_id),
            ),
            "fk_rfq_suppliers_contact",
        ),
        (
            RfqSupplier(**office.ids(), rfq_id=rfq_id, supplier_id=other_id, decline_note="x"),
            "ck_rfq_suppliers_note_of_a_refusal",
        ),
    ]
    for record, constraint in again:
        assert await violated_constraint(office.session, record) == constraint


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"supplier_id": None}, "fk_supplier_quotations_asked_supplier"),
        ({"total": 9}, "ck_supplier_quotations_total_adds_up"),
        ({"lines_total": -1, "total": -1}, "ck_supplier_quotations_never_negative"),
        ({"valid_until": date(2025, 12, 31)}, "ck_supplier_quotations_valid_when_received"),
        ({"lead_time_days": -1}, "ck_supplier_quotations_lead_time_days_range"),
    ],
)
async def test_quotation_rules(
    office: PurchasingOffice, request_id: uuid.UUID, values: dict[str, Any], constraint: str
) -> None:
    supplier_id, stranger = await office.supplier(), await office.supplier()
    rfq_id = await office.rfq(request_id, supplier_id)
    if "supplier_id" in values:
        values = {"supplier_id": stranger}
    defaults = {
        "supplier_id": supplier_id,
        "received_on": NOW.date(),
        "currency_code": "EGP",
        "lines_total": 10,
        "total": 10,
    }
    record = SupplierQuotation(**office.ids(), rfq_id=rfq_id, **(defaults | values))
    assert await violated_constraint(office.session, record) == constraint


async def test_quoted_once_and_selected_from_its_own(
    office: PurchasingOffice, request_id: uuid.UUID
) -> None:
    supplier_id, by = await office.supplier(), (await office.person()).user_id
    rfq_id = await office.rfq(request_id, supplier_id)
    other = await office.rfq(request_id, supplier_id)
    quotation_id = await office.quotation(rfq_id, supplier_id, "5")
    [line_id] = await office.rfq_line_ids(rfq_id)
    second_line = SupplierQuotationLine(
        **office.ids(), quotation_id=quotation_id, rfq_line_id=line_id, unit_price=1
    )
    assert await violated_constraint(office.session, second_line) == (
        "uq_supplier_quotation_lines_quotation_id_rfq_line_id"
    )
    choice = {"quotation_id": quotation_id, "selected_by_id": by, "selected_at": NOW}
    of_another = SupplierSelection(**office.ids(), rfq_id=other, reason="x", **choice)
    assert await violated_constraint(office.session, of_another) == (
        "fk_supplier_selections_quotation"
    )
    without = SupplierSelection(**office.ids(), rfq_id=rfq_id, reason="", **choice)
    assert await violated_constraint(office.session, without) == "ck_supplier_selections_says_why"
    await office.selection(rfq_id, quotation_id, by)
    twice = SupplierSelection(**office.ids(), rfq_id=rfq_id, reason="x", **choice)
    assert await violated_constraint(office.session, twice) == "uq_supplier_selections_rfq_id"
