"""Who decides on an invoice that doesn't match (SoD-05, D-171): somebody who didn't enter it, and
had no part in its order."""

import uuid
from typing import Any

import httpx
import pytest

from app.modules.approvals.tests.support import Person
from app.modules.procurement.models import PURCHASE_ORDER
from app.modules.procurement.permissions import (
    MATCH_EXCEPTIONS_APPROVE,
    ORDERS_CREATE,
    SUPPLIER_INVOICES_VIEW,
)
from app.modules.procurement.tests.support import ORDERS, Api, PurchasingOffice, made
from app.modules.procurement.tests.yard import Yard
from tests.support.access import Caller
from tests.support.api import error_code

INVOLVED = (403, "procurement.involved")


@pytest.fixture
async def invoice(yard: Yard) -> dict[str, Any]:
    """An exception, since nothing came."""
    return made(await yard.invoice(yard.billed(0, "10", "5"), yard.billed(1, "2", "100")))


async def test_somebody_else_accepts_it(yard: Yard, other: Api, invoice: dict[str, Any]) -> None:
    assert invoice["can_decide"] is False
    assert error_code(await yard.act(invoice, "approve")) == INVOLVED
    assert error_code(await yard.act(invoice, "reject", note="Synthetic")) == INVOLVED
    accepted = made(await yard.act(invoice, "approve", by=other, note="Agreed by phone"))
    assert (accepted["status"], accepted["decision_note"]) == ("approved", "Agreed by phone")
    assert accepted["decided_by"]["id"] == str(other.caller.user_id)
    # What was wrong stays to be read.
    assert len(accepted["problems"]) == 2
    # Accepted before anything came: the order still waits for the goods, and is billed then.
    assert (await yard.order())["status"] == "sent"
    numbers = {"serial_numbers": ["S-1", "S-2"]}
    made(await yard.receive(yard.goods(0, "10"), yard.goods(1, "2", **numbers)))
    assert (await yard.order())["status"] == "billed"


async def test_a_refused_one_is_not_owed_and_not_entered_again(
    yard: Yard, other: Api, invoice: dict[str, Any]
) -> None:
    wordless = await yard.act(invoice, "reject", by=other)
    assert wordless.status_code == 422
    refused = made(await yard.act(invoice, "reject", by=other, note="Never ordered"))
    assert refused["status"] == "rejected"
    again = await yard.invoice(yard.billed(0, "10", "5"))
    assert error_code(again) == (409, "duplicate_record")
    # What it billed doesn't count for the one that corrects it.
    made(await yard.receive(yard.goods(0, "10")))
    right = made(await yard.invoice(yard.billed(0, "10", "5"), supplier_invoice_no="SYN-B"))
    assert right["status"] == "matched"
    late = await yard.act(refused, "approve", by=other)
    assert error_code(late) == (409, "invalid_state_transition")


async def test_not_whoever_made_or_approved_the_order(
    client: httpx.AsyncClient, office: PurchasingOffice, yard: Yard, invoice: dict[str, Any]
) -> None:
    order = await yard.order()
    for role in ("made_by", "approved_by"):
        person = Person(uuid.UUID(order[role]["id"]), uuid.uuid7())
        api = Api(client, _deciding(office, person))
        read = made(await api.get(f"/api/v1/supplier-invoices/{invoice['id']}"))
        assert read["can_decide"] is False
        assert error_code(await yard.act(invoice, "approve", by=api)) == INVOLVED


async def test_not_whoever_took_part_in_the_orders_approval_or_changed_it(
    client: httpx.AsyncClient, api: Api, office: PurchasingOffice, yard: Yard
) -> None:
    """The first of two approvers, whom the order doesn't name, and who opened it again."""
    first, last, reviser = [await office.person() for _ in range(3)]
    await office.approved_by(first, last, entity_type=PURCHASE_ORDER)
    request_id = await office.request(api.caller.user_id, (3,), status="approved")
    supplier_id = await office.approved_supplier()
    order_id = await office.order(request_id, supplier_id, api.caller.user_id, (3, "10"))
    url = f"{ORDERS}/{order_id}"

    async def approved(version: int) -> dict[str, Any]:
        made(await api.post(f"{url}/actions/submit", version=version))
        await office.decide(client, first)
        await office.decide(client, last)
        return made(await api.get(url))

    order = await approved(1)
    codes = (ORDERS_CREATE, "procurement.view")
    revising = Api(client, office.caller(reviser, *codes))
    reason = {"version": order["version"], "reason": "Synthetic"}
    draft = made(await revising.post(f"{url}/actions/revise", **reason))
    order = await approved(draft["version"])
    made(await api.post(f"{url}/actions/send", version=order["version"]))
    [line_id] = await office.order_line_ids(order_id)
    line = {"order_line_id": str(line_id), "quantity": "3", "unit_price": "10"}
    invoice = made(await yard.invoice(line, purchase_order_id=str(order_id)))
    for person in (first, last, reviser):
        involved = Api(client, _deciding(office, person))
        assert error_code(await yard.act(invoice, "approve", by=involved)) == INVOLVED
    stranger = Api(client, _deciding(office, await office.person()))
    made(await yard.act(invoice, "approve", by=stranger))


async def test_charges_without_an_order_always_need_somebody(
    yard: Yard, other: Api, office: PurchasingOffice
) -> None:
    charge = {"kind": "customs", "amount": "30"}
    values = {"purchase_order_id": None, "supplier_id": str(await office.supplier())}
    invoice = made(await yard.invoice(charges=[charge], **values))
    assert [each["problem"] for each in invoice["problems"]] == ["no_order"]
    assert invoice["purchase_order"] is None
    assert error_code(await yard.act(invoice, "approve")) == INVOLVED
    made(await yard.act(invoice, "approve", by=other))


def _deciding(office: PurchasingOffice, person: Person) -> Caller:
    return office.caller(person, MATCH_EXCEPTIONS_APPROVE, SUPPLIER_INVOICES_VIEW)
