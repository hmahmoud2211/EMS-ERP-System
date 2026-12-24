"""A purchase order's approval, with the real engine (D-089, D-169, BUSINESS_WORKFLOWS B6): by
somebody other than who made it (SoD-05), for a supplier on the approved list."""

import json
import uuid
from datetime import UTC, datetime
from typing import Any

import httpx
import pytest
from sqlalchemy import select

from app.modules.approvals.tests.support import Person, approval_of, assignees
from app.modules.procurement.models import (
    PURCHASE_ORDER,
    PurchaseOrder,
    Supplier,
)
from app.modules.procurement.permissions import ORDERS_CREATE, VIEW
from app.modules.procurement.tests.support import ORDERS, Api, PurchasingOffice, made
from app.shared.models.audit import AuditEvent
from app.shared.services.scope import DataScope
from tests.support.access import Caller
from tests.support.api import error_code

ABOVE_1000 = {"field": "amount", "op": "gt", "value": "1000", "currency": "EGP"}
UNQUOTED = {"field": "price_basis", "op": "eq", "value": "unquoted"}


@pytest.fixture
async def approver(office: PurchasingOffice) -> Person:
    """Of every order."""
    person = await office.person()
    await office.approved_by(person, entity_type=PURCHASE_ORDER)
    return person


@pytest.fixture
async def request_id(office: PurchasingOffice) -> uuid.UUID:
    return await office.request((await office.person()).user_id, (3,), status="approved")


@pytest.fixture
async def order_id(office: PurchasingOffice, request_id: uuid.UUID, manager: Caller) -> uuid.UUID:
    supplier_id = await office.approved_supplier()
    return await office.order(request_id, supplier_id, manager.user_id, (3, "417.13"))


def _act(order_id: uuid.UUID, action: str) -> str:
    return f"{ORDERS}/{order_id}/actions/{action}"


async def test_needs_a_way_to_approve_orders(api: Api, order_id: uuid.UUID) -> None:
    response = await api.post(_act(order_id, "submit"), version=1)
    assert error_code(response) == (409, "procurement.approval_unavailable")


async def test_is_approved_by_somebody_who_only_reads_it_to_decide(
    api: Api,
    client: httpx.AsyncClient,
    office: PurchasingOffice,
    approver: Person,
    order_id: uuid.UUID,
) -> None:
    reader = Api(client, office.caller(approver))
    url = f"{ORDERS}/{order_id}"
    assert error_code(await reader.get(url)) == (404, "not_found")
    sent = made(await api.post(_act(order_id, "submit"), version=1))
    assert (sent["status"], sent["committed"]) == ("in_review", None)
    # The amounts are what they decide on.
    read = made(await reader.get(url))
    assert (read["can_manage"], float(read["total"]["amount"])) == (False, 1251.39)
    await office.decide(client, approver)
    approved = made(await api.get(url))
    assert approved["status"] == "approved"
    assert approved["approved_by"]["id"] == str(approver.user_id)
    assert approved["committed"] == approved["total"]
    assert error_code(await reader.get(url)) == (404, "not_found")


async def test_neither_who_made_it_nor_who_sent_it_approves_it(
    client: httpx.AsyncClient, office: PurchasingOffice, second: Caller, request_id: uuid.UUID
) -> None:
    maker = await office.person()
    await office.approved_by(maker, entity_type=PURCHASE_ORDER)
    order_id = await office.order(
        *(request_id, await office.approved_supplier(), maker.user_id), (1, "1")
    )
    made(await Api(client, second).post(_act(order_id, "submit"), version=1))
    instance = await approval_of(office.session, order_id)
    assigned = set(await assignees(office.session, instance.id))
    assert not {maker.user_id, second.user_id} & assigned


async def test_nobody_approves_it_by_leaving_it_out(
    client: httpx.AsyncClient,
    api: Api,
    other: Api,
    office: PurchasingOffice,
    order_id: uuid.UUID,
    manager: Caller,
) -> None:
    """The only step is for larger orders, so the engine would approve a small one in the name of
    whoever sends it: who made it, or somebody else."""
    person = await office.person()
    await office.approved_by(person, conditions={1: ABOVE_1000}, entity_type=PURCHASE_ORDER)
    supplier_id = await office.approved_supplier()
    wanted = await office.request((await office.person()).user_id, status="approved")
    small = await office.order(wanted, supplier_id, manager.user_id, (1, "1"))
    for sender in (api, other):
        refused = await sender.post(_act(small, "submit"), version=1)
        assert error_code(refused) == (409, "procurement.order_needs_approver")
        await office.session.rollback()
        order = await office.reload(PurchaseOrder, small)
        assert (order.status, order.approved_by_id, order.committed_total) == ("draft", None, None)
    # Nor one that comes back smaller.
    made(await api.post(_act(order_id, "submit"), version=1))
    await office.decide(client, person, "return")
    returned = made(await api.get(f"{ORDERS}/{order_id}"))
    line = {"request_line_id": returned["lines"][0]["request_line_id"], "quantity": "1"}
    lines = [line | {"unit_price": "1"}]
    url = f"{ORDERS}/{order_id}"
    fewer = made(await api.patch(url, version=returned["version"], lines=lines))
    refused = await api.post(_act(order_id, "submit"), version=fewer["version"])
    assert error_code(refused) == (409, "procurement.order_needs_approver")


async def test_whoever_sends_a_returned_one_again_does_not_approve_it(
    api: Api, client: httpx.AsyncClient, office: PurchasingOffice, order_id: uuid.UUID
) -> None:
    approver, buyer = await office.person(), await office.person()
    await office.approved_by(approver, buyer, entity_type=PURCHASE_ORDER)
    made(await api.post(_act(order_id, "submit"), version=1))
    await office.decide(client, approver, "return")
    version = made(await api.get(f"{ORDERS}/{order_id}"))["version"]
    again = Api(client, office.caller(buyer, ORDERS_CREATE))
    made(await again.post(_act(order_id, "submit"), version=version))
    await office.decide(client, approver)
    instance = await approval_of(office.session, order_id)
    assert buyer.user_id not in await assignees(office.session, instance.id)


async def test_what_its_prices_rest_on_decides_who_approves(
    api: Api, client: httpx.AsyncClient, office: PurchasingOffice, order_id: uuid.UUID
) -> None:
    first, director = await office.person(), await office.person()
    await office.approved_by(
        *(first, director), conditions={2: UNQUOTED}, entity_type=PURCHASE_ORDER
    )
    made(await api.post(_act(order_id, "submit"), version=1))
    await office.decide(client, first)
    assert (await office.reload(PurchaseOrder, order_id)).status == "in_review"
    await office.decide(client, director)
    assert (await office.reload(PurchaseOrder, order_id)).status == "approved"


@pytest.mark.usefixtures("approver")
async def test_its_supplier_is_on_the_approved_list(
    api: Api, office: PurchasingOffice, request_id: uuid.UUID, manager: Caller
) -> None:
    unreviewed = await office.supplier()
    order_id = await office.order(request_id, unreviewed, manager.user_id, (1, "1"))
    refused = await api.post(_act(order_id, "submit"), version=1)
    assert error_code(refused) == (409, "procurement.supplier_not_approved")
    supplier = await office.reload(Supplier, unreviewed)
    supplier.approval_status, supplier.approval_note = "refused", "Synthetic"
    supplier.approval_decided_at = datetime.now(UTC)
    supplier.approval_decided_by_id = manager.user_id
    await office.session.commit()
    refused = await api.post(_act(order_id, "submit"), version=1)
    assert error_code(refused) == (409, "procurement.supplier_refused")


@pytest.mark.usefixtures("approver")
async def test_its_quotation_is_still_the_selected_one(
    api: Api, office: PurchasingOffice, request_id: uuid.UUID, manager: Caller
) -> None:
    supplier_id = await office.approved_supplier()
    rfq_id = await office.rfq(request_id, supplier_id)
    quotation_id = await office.quotation(rfq_id, supplier_id, "10")
    order_id = await office.order(
        *(request_id, supplier_id, manager.user_id, (1, "10")), quotation_id=quotation_id
    )
    refused = await api.post(_act(order_id, "submit"), version=1)
    assert error_code(refused) == (409, "procurement.quotation_not_selected")
    await office.selection(rfq_id, quotation_id, manager.user_id)
    made(await api.post(_act(order_id, "submit"), version=1))


async def test_comes_back_changes_and_goes_again_or_is_withdrawn(
    api: Api,
    client: httpx.AsyncClient,
    office: PurchasingOffice,
    approver: Person,
    order_id: uuid.UUID,
) -> None:
    url = f"{ORDERS}/{order_id}"
    sent = made(await api.post(_act(order_id, "submit"), version=1))
    locked = await api.patch(url, version=sent["version"], title="x")
    assert error_code(locked) == (409, "procurement.order_locked")
    await office.decide(client, approver, "return")
    returned = made(await api.get(url))
    changed = made(await api.patch(url, version=returned["version"], title="Clearer"))
    again = made(await api.post(_act(order_id, "submit"), version=changed["version"]))
    assert again["approval"]["workflow_instance_id"] == returned["approval"]["workflow_instance_id"]
    await office.decide(client, approver, "return")
    version = made(await api.get(url))["version"]
    draft = made(await api.post(_act(order_id, "withdraw"), version=version))
    assert (draft["status"], draft["submitted_at"]) == ("draft", None)


async def test_a_revision_is_approved_anew_and_commits_to_its_own_total(
    api: Api,
    client: httpx.AsyncClient,
    office: PurchasingOffice,
    approver: Person,
    order_id: uuid.UUID,
) -> None:
    url = f"{ORDERS}/{order_id}"

    async def decided(version: int, action: str) -> dict[str, Any]:
        made(await api.post(_act(order_id, "submit"), version=version))
        await office.decide(client, approver, action)
        return made(await api.get(url))

    async def revised(version: int, delivery_cost: str) -> int:
        draft = made(await api.post(_act(order_id, "revise"), version=version, reason="x"))
        changed = await api.patch(url, version=draft["version"], delivery_cost=delivery_cost)
        number: int = made(changed)["version"]
        return number

    first = await decided(1, "approve")
    rejected = await decided(await revised(first["version"], "50"), "reject")
    # The supplier still has what was approved before.
    assert (rejected["status"], rejected["committed"]) == ("rejected", first["total"])
    second = await decided(await revised(rejected["version"], "20"), "approve")
    assert (second["status"], second["revision_no"]) == ("approved", 3)
    assert second["committed"] == second["total"]
    assert float(second["total"]["amount"]) == 1271.39
    assert [each["status"] for each in second["revisions"]] == ["rejected", "approved"]


async def test_a_narrow_view_reaches_the_orders_of_its_requests(
    client: httpx.AsyncClient, office: PurchasingOffice, order_id: uuid.UUID, manager: Caller
) -> None:
    asker = await office.person()
    own_request = await office.request(asker.user_id, status="approved")
    own = await office.order(own_request, await office.supplier(), manager.user_id, (1, "1"))
    api = Api(client, office.caller(asker, VIEW, scope=DataScope.OWN))
    assert await api.ids(ORDERS) == [str(own)]
    assert made(await api.get(f"{ORDERS}/{own}"))["total"] is None
    assert error_code(await api.get(f"{ORDERS}/{order_id}")) == (404, "not_found")


@pytest.mark.usefixtures("approver")
async def test_the_audit_trail_keeps_no_amount(
    api: Api, office: PurchasingOffice, order_id: uuid.UUID
) -> None:
    changed = made(await api.patch(f"{ORDERS}/{order_id}", version=1, delivery_cost="518.24"))
    lines = [{"request_line_id": changed["lines"][0]["request_line_id"], "quantity": "1"}]
    lines[0]["unit_price"] = "733.91"
    url = f"{ORDERS}/{order_id}"
    made(await api.patch(url, version=changed["version"], lines=lines))
    statement = select(AuditEvent).where(AuditEvent.organization_id == office.organization_id)
    events = (await office.session.execute(statement)).scalars().all()
    recorded = json.dumps([[event.changes, event.details] for event in events], default=str)
    assert "procurement.purchase_order_line" in {event.entity_type for event in events}
    for amount in ("417.13", "518.24", "733.91"):
        assert amount not in recorded
