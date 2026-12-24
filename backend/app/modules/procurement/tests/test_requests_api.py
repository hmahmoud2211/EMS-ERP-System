"""Purchase requests over the API (D-167): what they ask for, what they are for, and when they
change."""

import uuid
from datetime import UTC, datetime
from typing import Any

import pytest

from app.modules.procurement.models import PurchaseRequest
from app.modules.procurement.tests.support import REQUESTS, Api, PurchasingOffice, made
from tests.support.api import error_code, field_errors


async def _body(office: PurchasingOffice, *lines: dict[str, Any], **values: Any) -> dict[str, Any]:
    if not lines:
        lines = (
            {"description": "Synthetic", "unit_id": str(await office.unit()), "quantity": "2"},
        )
    origin = {"department_id": str(office.staff.records.department_id)}
    if {"department_id", "warehouse_id", "source"} & values.keys():
        origin = {}
    base = {"title": "Synthetic tools", "currency_code": "EGP", "lines": list(lines)}
    return base | origin | values


async def test_asks_for_products_and_for_what_is_not_in_the_catalogue(
    api: Api, office: PurchasingOffice, manager_id: str
) -> None:
    product_id, unit_id = await office.product(), await office.unit(decimal_places=2)
    body = await _body(
        office,
        {"product_id": str(product_id), "quantity": "4", "estimated_unit_price": "12.5"},
        {
            "description": "Calibration of a synthetic meter",
            "unit_id": str(unit_id),
            "quantity": "1.25",
            "estimated_unit_price": "100",
            "note": "On site",
        },
        needed_by="2027-01-15",
        reason="The old ones are worn out",
    )
    request = made(await api.post(REQUESTS, **body))
    assert request["number"].startswith("PR-")
    assert (request["status"], request["origin"]) == ("draft", "department")
    assert request["requested_by"]["id"] == manager_id
    assert request["estimated_total"] == {"amount": "175.0000", "currency": "EGP"}
    first, second = request["lines"]
    assert (first["product"]["id"], first["description"]) == (str(product_id), None)
    assert first["unit"] == first["product"]["unit"]
    assert (second["product"], second["unit"]["id"]) == (None, str(unit_id))
    assert (request["budget_check"], request["approval"], request["can_manage"]) == (
        None,
        None,
        True,
    )
    assert made(await api.get(f"{REQUESTS}/{request['id']}")) == request


async def test_has_no_total_while_a_price_is_missing(api: Api, office: PurchasingOffice) -> None:
    unit_id = str(await office.unit())
    priced = {"description": "Priced", "unit_id": unit_id, "quantity": "1"}
    priced["estimated_unit_price"] = "10"
    unpriced = {"description": "Unpriced", "unit_id": unit_id, "quantity": "1"}
    request = made(await api.post(REQUESTS, **await _body(office, priced, unpriced)))
    assert request["estimated_total"] is None


async def test_is_for_exactly_one_thing(api: Api, office: PurchasingOffice) -> None:
    warehouse_id = str(await office.warehouse())
    department_id = str(office.staff.records.department_id)
    both = await _body(office, department_id=department_id, warehouse_id=warehouse_id)
    assert field_errors(await api.post(REQUESTS, **both)) == {("warehouse_id", "invalid_choice")}
    none = await _body(office, department_id=None)
    assert field_errors(await api.post(REQUESTS, **none)) == {
        *(("department_id", "required"), ("warehouse_id", "required"), ("source", "required")),
    }
    request = made(await api.post(REQUESTS, **await _body(office, warehouse_id=warehouse_id)))
    assert (request["origin"], request["warehouse"]["id"]) == ("warehouse", warehouse_id)
    unknown = {"type": "synthetic.job", "id": str(uuid.uuid7())}
    response = await api.post(REQUESTS, **await _body(office, source=unknown))
    assert field_errors(response) == {("source", "invalid_reference")}


async def test_a_line_names_a_product_or_describes_something_in_a_unit(
    api: Api, office: PurchasingOffice
) -> None:
    product_id, unit_id = str(await office.product()), str(await office.unit())
    lines = [
        {"quantity": "1"},
        {"description": "Without its unit", "quantity": "1"},
        {"product_id": product_id, "unit_id": unit_id, "quantity": "1"},
        {"product_id": product_id, "description": "Both", "quantity": "1"},
    ]
    response = await api.post(REQUESTS, **await _body(office, *lines))
    assert field_errors(response) == {
        ("lines.0.description", "required"),
        ("lines.0.unit_id", "required"),
        ("lines.1.unit_id", "required"),
        ("lines.2.unit_id", "invalid_choice"),
        ("lines.3.description", "invalid_choice"),
    }
    nothing = await _body(office, {"product_id": product_id, "quantity": "0"})
    assert field_errors(await api.post(REQUESTS, **nothing)) == {
        ("lines.0.quantity", "out_of_range")
    }
    assert (await api.post(REQUESTS, **(await _body(office) | {"lines": []}))).status_code == 422


async def test_everything_wrong_with_its_lines_is_told_at_once(
    api: Api, office: PurchasingOffice, elsewhere: PurchasingOffice
) -> None:
    lines = [
        {"product_id": str(await office.product(status="inactive")), "quantity": "1"},
        {"product_id": str(await elsewhere.product()), "quantity": "1"},
        {"product_id": str(await office.product()), "quantity": "1.5"},
        {"description": "x", "unit_id": str(await elsewhere.unit()), "quantity": "1"},
    ]
    response = await api.post(REQUESTS, **await _body(office, *lines))
    assert field_errors(response) == {
        ("lines.0.product_id", "inactive_reference"),
        ("lines.1.product_id", "invalid_reference"),
        ("lines.2.quantity", "invalid_format"),
        ("lines.3.unit_id", "invalid_reference"),
    }


async def test_a_total_beyond_what_can_be_kept_is_refused(
    api: Api, office: PurchasingOffice
) -> None:
    line = {"description": "x", "unit_id": str(await office.unit()), "quantity": "1000000000"}
    line["estimated_unit_price"] = "1000000000000"
    response = await api.post(REQUESTS, **await _body(office, line))
    assert field_errors(response) == {("lines", "out_of_range")}


async def test_a_draft_changes_and_its_lines_are_replaced(
    api: Api, office: PurchasingOffice
) -> None:
    request = made(await api.post(REQUESTS, **await _body(office)))
    line = {"product_id": str(await office.product()), "quantity": "7"}
    changed = made(
        await api.patch(f"{REQUESTS}/{request['id']}", version=request["version"], lines=[line])
    )
    assert [each["quantity"] for each in changed["lines"]] == ["7.0000"]
    assert changed["version"] > request["version"]
    stale = await api.patch(f"{REQUESTS}/{request['id']}", version=1, title="Stale")
    assert error_code(stale) == (409, "version_conflict")
    assert (await api.delete(f"{REQUESTS}/{request['id']}")).status_code == 204
    assert error_code(await api.get(f"{REQUESTS}/{request['id']}")) == (404, "not_found")


@pytest.mark.parametrize("status", ["in_review", "approved", "rejected", "cancelled"])
async def test_what_was_sent_or_decided_is_locked(
    api: Api, office: PurchasingOffice, status: str
) -> None:
    asker = await office.person()
    extra: dict[str, Any] = {}
    if status == "cancelled":
        extra = {"cancelled_at": datetime.now(UTC), "cancel_reason": "Synthetic"}
    request_id = await office.request(asker.user_id, status=status, **extra)
    url = f"{REQUESTS}/{request_id}"
    changed = await api.patch(url, version=1, title="Changed")
    assert error_code(changed) == (409, "procurement.request_locked")
    assert error_code(await api.delete(url)) == (409, "procurement.request_locked")


async def test_an_approved_one_is_cancelled_with_a_reason(
    api: Api, office: PurchasingOffice
) -> None:
    asker = await office.person()
    request_id = await office.request(asker.user_id, status="approved")
    url = f"{REQUESTS}/{request_id}/actions/cancel"
    assert field_errors(await api.post(url, version=1)) == {("reason", "required")}
    cancelled = made(await api.post(url, version=1, reason="No longer needed"))
    assert (cancelled["status"], cancelled["cancel_reason"]) == ("cancelled", "No longer needed")
    draft = await office.request(asker.user_id)
    response = await api.post(f"{REQUESTS}/{draft}/actions/cancel", version=1, reason="x")
    assert error_code(response) == (409, "invalid_state_transition")


async def test_the_list_is_filtered_and_searched(api: Api, office: PurchasingOffice) -> None:
    asker = await office.person()
    warehouse_id = await office.warehouse()
    draft = await office.request(asker.user_id, title="Synthetic valves")
    approved = await office.request(asker.user_id, status="approved", warehouse_id=warehouse_id)
    assert await api.ids(REQUESTS) == [str(approved), str(draft)]
    assert await api.ids(REQUESTS, status="approved") == [str(approved)]
    assert await api.ids(REQUESTS, warehouse_id=str(warehouse_id)) == [str(approved)]
    assert await api.ids(REQUESTS, q="valves") == [str(draft)]
    assert (await office.reload(PurchaseRequest, draft)).status == "draft"
