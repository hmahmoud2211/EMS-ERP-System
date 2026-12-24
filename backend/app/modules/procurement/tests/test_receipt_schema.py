"""Database rules of goods receipts, inspections, and returns (DATABASE_SCHEMA §19, D-170)."""

import uuid
from datetime import UTC, datetime
from typing import Any

import pytest
from sqlalchemy import select

from app.modules.procurement.models import (
    GoodsReceipt,
    GoodsReceiptLine,
    PurchaseOrder,
    PurchaseOrderLine,
    PurchaseReturn,
    QualityInspection,
    QualityInspectionLine,
)
from app.modules.procurement.tests.support import START, PurchasingOffice
from tests.support.constraints import violated_constraint


@pytest.fixture
async def given(office: PurchasingOffice) -> dict[str, uuid.UUID]:
    """A receipt of 2 of the 5 ordered."""
    maker, approver = await office.person(), await office.person()
    request_id = await office.request(maker.user_id, (5,), status="approved")
    order_id = await office.order(
        *(request_id, await office.supplier(), maker.user_id, (5, "10")),
        status="sent",
        approved_by_id=approver.user_id,
    )
    receipt_id = await office.goods_receipt(order_id, maker.user_id, 2, number="GRN-TAKEN")
    line = select(GoodsReceiptLine.id).where(GoodsReceiptLine.goods_receipt_id == receipt_id)
    return {
        "order_id": order_id,
        "receipt_id": receipt_id,
        "line_id": (await office.session.execute(line)).scalar_one(),
        "person_id": maker.user_id,
    }


async def _violated(office: PurchasingOffice, model: Any, record_id: uuid.UUID, **to: Any) -> Any:
    record = await office.reload(model, record_id)
    for name, value in to.items():
        setattr(record, name, value)
    return await violated_constraint(office.session, record)


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"returned_quantity": 3}, "returned_came"),
        (
            {"accepted_quantity": 1, "rejected_quantity": 2, "returned_quantity": 2},
            "inspected_came",
        ),
        ({"rejected_quantity": 1}, "rejected_went_back"),
        ({"unit_cost": -1}, "cost_never_negative"),
        ({"quantity": 0}, "quantity_positive"),
    ],
)
async def test_line_rules(
    office: PurchasingOffice,
    given: dict[str, uuid.UUID],
    values: dict[str, int],
    constraint: str,
) -> None:
    violated = await _violated(office, GoodsReceiptLine, given["line_id"], **values)
    assert violated == f"ck_goods_receipt_lines_{constraint}"


async def test_no_more_comes_than_was_ordered(
    office: PurchasingOffice, given: dict[str, uuid.UUID]
) -> None:
    [line_id] = await office.order_line_ids(given["order_id"])
    violated = await _violated(office, PurchaseOrderLine, line_id, received_quantity=6)
    assert violated == "ck_purchase_order_lines_received_was_ordered"


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"committed_total": None}, "commits_what_was_approved"),
        ({"committed_total": 51}, "commits_what_was_approved"),
        ({"status": "received"}, "commits_what_was_approved"),
        ({"status": "closed", "committed_total": None}, "closed_has_a_reason"),
        ({"sent_at": None}, "sent_has_time"),
    ],
)
async def test_order_rules(
    office: PurchasingOffice,
    given: dict[str, uuid.UUID],
    values: dict[str, Any],
    constraint: str,
) -> None:
    violated = await _violated(office, PurchaseOrder, given["order_id"], **values)
    assert violated == f"ck_purchase_orders_{constraint}"


async def test_receipts_and_returns(office: PurchasingOffice, given: dict[str, uuid.UUID]) -> None:
    base = {"purchase_order_id": given["order_id"], "received_on": START, "exchange_rate": 1}
    base |= {"received_by_id": given["person_id"]}
    back = {"number": "PRT-1", "goods_receipt_id": given["receipt_id"], "returned_on": START}
    back |= {"returned_by_id": given["person_id"]}
    records: list[tuple[Any, str]] = [
        (
            GoodsReceipt(**office.ids(), **base, number="GRN-TAKEN"),
            "uq_goods_receipts_organization_id_number",
        ),
        (
            GoodsReceipt(**office.ids(), **(base | {"exchange_rate": 0}), number="GRN-2"),
            "ck_goods_receipts_rate_positive",
        ),
        (
            PurchaseReturn(**office.ids(), **back, reason="rejected"),
            "ck_purchase_returns_rejected_by_an_inspection",
        ),
        (
            PurchaseReturn(**office.ids(), **back, reason="unknown"),
            "ck_purchase_returns_reason",
        ),
    ]
    for record, constraint in records:
        assert await violated_constraint(office.session, record) == constraint


async def test_what_is_rejected_has_a_finding(
    office: PurchasingOffice, given: dict[str, uuid.UUID]
) -> None:
    inspection_id = await office.add(
        QualityInspection(
            **office.ids(),
            goods_receipt_id=given["receipt_id"],
            inspected_on=datetime.now(UTC).date(),
            inspected_by_id=given["person_id"],
        )
    )
    for accepted, rejected, constraint in (
        (0, 1, "rejection_has_a_finding"),
        (0, 0, "inspects_something"),
    ):
        line = QualityInspectionLine(
            **office.ids(),
            quality_inspection_id=inspection_id,
            goods_receipt_line_id=given["line_id"],
            accepted_quantity=accepted,
            rejected_quantity=rejected,
        )
        violated = await violated_constraint(office.session, line)
        assert violated == f"ck_quality_inspection_lines_{constraint}"
