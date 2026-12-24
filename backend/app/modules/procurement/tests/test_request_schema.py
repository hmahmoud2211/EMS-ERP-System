"""Database rules of purchase requests (DATABASE_SCHEMA §19, D-167)."""

import uuid
from datetime import UTC, datetime
from typing import Any

import pytest

from app.modules.procurement.models import PurchaseRequest, PurchaseRequestLine
from app.modules.procurement.tests.support import PurchasingOffice
from tests.support.constraints import violated_constraint

NOW = datetime(2026, 1, 1, tzinfo=UTC)
SENT = {"submitted_at": NOW, "budget_check": "not_checked"}


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"number": "PR-TAKEN"}, "uq_purchase_requests_organization_id_number"),
        ({"department_id": None}, "ck_purchase_requests_for_one_thing"),
        (
            {"source_id": uuid.uuid7(), "source_type": "synthetic.job"},
            "ck_purchase_requests_for_one_thing",
        ),
        ({"source_type": "synthetic.job"}, "ck_purchase_requests_source_whole"),
        ({"estimated_total": -1}, "ck_purchase_requests_total_never_negative"),
        ({"status": "in_review"}, "ck_purchase_requests_sent_with_a_budget_check"),
        ({"budget_check": "over_budget"}, "ck_purchase_requests_sent_with_a_budget_check"),
        ({"status": "approved", **SENT}, "ck_purchase_requests_approved_has_time"),
        (
            {"status": "cancelled", "approved_at": NOW, **SENT},
            "ck_purchase_requests_cancelled_has_a_reason",
        ),
        ({"reason": "x" * 4001}, "ck_purchase_requests_reason_length"),
    ],
)
async def test_request_rules(
    office: PurchasingOffice, values: dict[str, Any], constraint: str
) -> None:
    asker = (await office.person()).user_id
    await office.request(asker, number="PR-TAKEN")
    defaults = {
        "number": "PR-NEW",
        "title": "Synthetic",
        "currency_code": "EGP",
        "requested_by_id": asker,
        "department_id": office.staff.records.department_id,
    }
    record = PurchaseRequest(**office.ids(), **(defaults | values))
    assert await violated_constraint(office.session, record) == constraint


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"description": None}, "ck_purchase_request_lines_names_one_thing"),
        ({"quantity": 0}, "ck_purchase_request_lines_quantity_positive"),
        ({"estimated_unit_price": -1}, "ck_purchase_request_lines_price_never_negative"),
        ({"position": 1}, "uq_purchase_request_lines_purchase_request_id_position"),
        ({"unit_id": uuid.uuid7()}, "fk_purchase_request_lines_unit"),
    ],
)
async def test_line_rules(
    office: PurchasingOffice, values: dict[str, Any], constraint: str
) -> None:
    request_id = await office.request((await office.person()).user_id)
    defaults = {"position": 2, "description": "S", "quantity": 1, "unit_id": await office.unit()}
    record = PurchaseRequestLine(
        **office.ids(), purchase_request_id=request_id, **(defaults | values)
    )
    assert await violated_constraint(office.session, record) == constraint
