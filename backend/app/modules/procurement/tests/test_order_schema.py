"""Database rules of purchase orders (DATABASE_SCHEMA §19, D-169)."""

import uuid
from datetime import UTC, datetime
from typing import Any

import pytest

from app.modules.procurement.models import (
    PurchaseOrder,
    PurchaseOrderLine,
    PurchaseOrderRevision,
)
from app.modules.procurement.tests.support import PurchasingOffice
from tests.support.constraints import violated_constraint

NOW = datetime(2026, 1, 1, tzinfo=UTC)
APPROVED = {"status": "approved", "approved_at": NOW, "total": 10, "lines_total": 10}


@pytest.fixture
async def given(office: PurchasingOffice) -> dict[str, Any]:
    maker = await office.person()
    request_id = await office.request(maker.user_id, status="approved")
    supplier_id = await office.supplier()
    await office.order(request_id, supplier_id, maker.user_id, number="PO-TAKEN")
    return {
        "number": "PO-NEW",
        "title": "Synthetic",
        "purchase_request_id": request_id,
        "supplier_id": supplier_id,
        "made_by_id": maker.user_id,
        "currency_code": "EGP",
        "lines_total": 0,
        "total": 0,
    }


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"number": "PO-TAKEN"}, "uq_purchase_orders_organization_id_number"),
        ({"total": 1}, "ck_purchase_orders_total_adds_up"),
        ({"delivery_cost": -1, "total": -1}, "ck_purchase_orders_never_negative"),
        ({"revision_no": 0}, "ck_purchase_orders_revision_positive"),
        ({"payment_terms_days": -1}, "ck_purchase_orders_payment_terms_days_range"),
        ({"notes": "x" * 4001}, "ck_purchase_orders_notes_length"),
        ({"status": "unknown"}, "ck_purchase_orders_status"),
        (APPROVED | {"approved_at": None}, "ck_purchase_orders_approved_by_somebody"),
        ({"status": "cancelled", "cancelled_at": NOW}, "ck_purchase_orders_cancelled_has_a_reason"),
        ({"sent_at": NOW}, "ck_purchase_orders_sent_has_time"),
    ],
)
async def test_order_rules(
    office: PurchasingOffice, given: dict[str, Any], values: dict[str, Any], constraint: str
) -> None:
    record = PurchaseOrder(**office.ids(), **(given | values))
    assert await violated_constraint(office.session, record) == constraint


async def test_whoever_made_it_never_approves_it_and_it_commits_to_its_total(
    office: PurchasingOffice, given: dict[str, Any]
) -> None:
    another = (await office.person()).user_id
    own = given | APPROVED | {"approved_by_id": given["made_by_id"], "committed_total": 10}
    record = PurchaseOrder(**office.ids(), **own)
    violated = await violated_constraint(office.session, record)
    assert violated == "ck_purchase_orders_approved_by_another"
    for committed in (None, 9):
        less = given | APPROVED | {"approved_by_id": another, "committed_total": committed}
        record = PurchaseOrder(**office.ids(), **less)
        violated = await violated_constraint(office.session, record)
        assert violated == "ck_purchase_orders_commits_what_was_approved"


async def test_its_contact_and_quotation_are_the_suppliers(
    office: PurchasingOffice, given: dict[str, Any]
) -> None:
    other_id = await office.supplier()
    rfq_id = await office.rfq(given["purchase_request_id"], other_id)
    quotation_id = await office.quotation(rfq_id, other_id, "1")
    wrong = {
        "fk_purchase_orders_contact": {"contact_id": await office.contact(other_id)},
        "fk_purchase_orders_quotation": {"quotation_id": quotation_id},
    }
    for constraint, values in wrong.items():
        record = PurchaseOrder(**office.ids(), **(given | values))
        assert await violated_constraint(office.session, record) == constraint


async def test_a_line_is_there_once_with_a_quantity_and_a_price(
    office: PurchasingOffice, given: dict[str, Any]
) -> None:
    [line_id] = await office.request_line_ids(given["purchase_request_id"])
    where = (given["purchase_request_id"], given["supplier_id"], given["made_by_id"])
    full, empty = await office.order(*where, (1, "1")), await office.order(*where)

    def line(order_id: uuid.UUID, quantity: int = 1, price: int = 1) -> PurchaseOrderLine:
        return PurchaseOrderLine(
            **office.ids(),
            purchase_order_id=order_id,
            purchase_request_line_id=line_id,
            quantity=quantity,
            unit_price=price,
        )

    for record, constraint in (
        (line(full), "uq_purchase_order_lines_purchase_order_id_purchase_request_line_id"),
        (line(empty, quantity=0), "ck_purchase_order_lines_quantity_positive"),
        (line(empty, price=-1), "ck_purchase_order_lines_price_never_negative"),
    ):
        # PostgreSQL shortens a name of more than 63 characters.
        violated = await violated_constraint(office.session, record)
        assert violated is not None
        assert violated[:50] == constraint[:50]


async def test_a_revision_keeps_what_was_decided_on(
    office: PurchasingOffice, given: dict[str, Any]
) -> None:
    where = (given["purchase_request_id"], given["supplier_id"], given["made_by_id"])
    record = PurchaseOrderRevision(
        **office.ids(),
        purchase_order_id=await office.order(*where),
        revision_no=1,
        status="draft",
        total=0,
        lines=[],
        reason="Synthetic",
        changed_by_id=given["made_by_id"],
    )
    violated = await violated_constraint(office.session, record)
    assert violated == "ck_purchase_order_revisions_status"
