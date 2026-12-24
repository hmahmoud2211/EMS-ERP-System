"""A purchase request's approval, with the real engine (D-089, D-167, BUSINESS_WORKFLOWS B2 and
B3): thresholds, the budget, and who may not approve it."""

import uuid

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.permissions import Caller as AnyCaller
from app.modules.approvals.tests.support import approval_of, assignees, latest_approval
from app.modules.procurement.models import PurchaseRequest, PurchaseRequestLine
from app.modules.procurement.tests.support import (
    MODULES,
    REQUESTS,
    Api,
    PurchasingOffice,
    made,
    switched_on,
)
from app.shared.registries import ModuleRegistry
from app.shared.services.record_sources import BudgetQuestion, BudgetStanding, PurchaseSource
from tests.support.access import Caller, GrantTable
from tests.support.api import error_code, field_errors
from tests.support.http import module_client

ABOVE_1000 = {"field": "amount", "op": "gt", "value": "1000", "currency": "EGP"}
OVER_BUDGET = {"field": "budget", "op": "eq", "value": "over_budget"}


def _act(request_id: uuid.UUID, action: str) -> str:
    return f"{REQUESTS}/{request_id}/actions/{action}"


async def test_needs_a_way_to_approve_requests(api: Api, office: PurchasingOffice) -> None:
    request_id = await office.request((await office.person()).user_id)
    response = await api.post(_act(request_id, "submit"), version=1)
    assert error_code(response) == (409, "procurement.approval_unavailable")


async def test_is_approved_by_somebody_who_only_reads_it_to_decide(
    api: Api, client: httpx.AsyncClient, office: PurchasingOffice
) -> None:
    approver = await office.person()
    await office.approved_by(approver)
    request_id = await office.request((await office.person()).user_id)
    sent = made(await api.post(_act(request_id, "submit"), version=1))
    assert (sent["status"], sent["budget_check"]) == ("in_review", "not_checked")
    reader = Api(client, office.caller(approver))
    assert made(await reader.get(f"{REQUESTS}/{request_id}"))["can_manage"] is False
    await office.decide(client, approver)
    approved = made(await api.get(f"{REQUESTS}/{request_id}"))
    assert (approved["status"], approved["approval"]["status"]) == ("approved", "approved")
    assert approved["approved_at"] is not None


@pytest.mark.parametrize(
    ("total", "steps"),
    [("1000", 1), ("1000.01", 2), (None, 2)],
    ids=["at the threshold", "above it", "unknown"],
)
async def test_a_threshold_decides_who_approves(
    api: Api, client: httpx.AsyncClient, office: PurchasingOffice, total: str | None, steps: int
) -> None:
    """An unknown total passes the step that an amount decides."""
    first, director = await office.person(), await office.person()
    await office.approved_by(first, director, conditions={2: ABOVE_1000})
    asker = await office.person()
    request_id = await office.request(asker.user_id, estimated_total=total)
    made(await api.post(_act(request_id, "submit"), version=1))
    await office.decide(client, first)
    status = (await office.reload(PurchaseRequest, request_id)).status
    assert status == ("approved" if steps == 1 else "in_review")
    if steps == 2:
        await office.decide(client, director)
        assert (await office.reload(PurchaseRequest, request_id)).status == "approved"


async def test_neither_who_asked_nor_who_sent_it_approves_it(
    api: Api, client: httpx.AsyncClient, office: PurchasingOffice, manager: Caller
) -> None:
    asker = await office.person()
    await office.approved_by(asker)
    request_id = await office.request(asker.user_id)
    made(await api.post(_act(request_id, "submit"), version=1))
    instance = await approval_of(office.session, request_id)
    assert not {asker.user_id, manager.user_id} & set(await assignees(office.session, instance.id))


async def test_comes_back_changes_and_goes_again_or_is_withdrawn(
    api: Api, client: httpx.AsyncClient, office: PurchasingOffice
) -> None:
    approver = await office.person()
    await office.approved_by(approver)
    request_id = await office.request((await office.person()).user_id)
    made(await api.post(_act(request_id, "submit"), version=1))
    await office.decide(client, approver, "return")
    returned = made(await api.get(f"{REQUESTS}/{request_id}"))
    changed = made(
        await api.patch(f"{REQUESTS}/{request_id}", version=returned["version"], title="Clearer")
    )
    again = made(await api.post(_act(request_id, "submit"), version=changed["version"]))
    assert again["status"] == "in_review"
    assert again["approval"]["workflow_instance_id"] == returned["approval"]["workflow_instance_id"]
    await office.decide(client, approver, "return")
    version = made(await api.get(f"{REQUESTS}/{request_id}"))["version"]
    draft = made(await api.post(_act(request_id, "withdraw"), version=version))
    assert (draft["status"], draft["submitted_at"], draft["budget_check"]) == ("draft", None, None)
    # A new approval of its own.
    made(await api.post(_act(request_id, "submit"), version=draft["version"]))
    await office.decide(client, approver, "reject")
    assert (await office.reload(PurchaseRequest, request_id)).status == "rejected"
    assert (await latest_approval(office.session, request_id)).status == "rejected"


async def test_a_product_out_of_use_since_is_not_sent(api: Api, office: PurchasingOffice) -> None:
    await office.approved_by(await office.person())
    request_id = await office.request((await office.person()).user_id)
    product_id = await office.product(status="inactive")
    await office.add(
        PurchaseRequestLine(
            **office.ids(),
            purchase_request_id=request_id,
            position=2,
            product_id=product_id,
            unit_id=await office.unit(),
            quantity=1,
        )
    )
    response = await api.post(_act(request_id, "submit"), version=1)
    assert field_errors(response) == {("lines.1.product_id", "inactive_reference")}


async def test_the_budget_of_a_source_is_asked(
    settings: Settings,
    db_session: AsyncSession,
    grants: GrantTable,
    office: PurchasingOffice,
    manager: Caller,
) -> None:
    """Over budget goes one step further; what the budget can't say isn't guessed."""
    job_id, asked = uuid.uuid7(), list[BudgetQuestion]()

    async def uses(_: AsyncSession, __: AnyCaller, record_id: uuid.UUID) -> bool:
        return record_id == job_id

    async def budget(_: AsyncSession, question: BudgetQuestion) -> BudgetStanding | None:
        asked.append(question)
        if question.currency_code != "EGP":
            return None
        over = question.amount > 500
        return BudgetStanding.OVER_BUDGET if over else BudgetStanding.WITHIN_BUDGET

    def extend(registry: ModuleRegistry) -> None:
        switched_on(registry)
        source = PurchaseSource("procurement.job", uses, budget=budget)
        registry.purchase_sources.add_sources("procurement", source)

    first, director = await office.person(), await office.person()
    await office.approved_by(first, director, conditions={2: OVER_BUDGET})
    unit_id = str(await office.unit())
    named = {"type": "procurement.job", "id": str(job_id)}

    async with module_client(settings, db_session, grants, *MODULES, extend=extend) as client:
        api = Api(client, manager)

        async def sent(price: str | None, currency: str = "EGP") -> tuple[str, str]:
            line = {"description": "x", "unit_id": unit_id, "quantity": "1"}
            body = {"title": "Synthetic", "currency_code": currency, "source": named}
            line |= {} if price is None else {"estimated_unit_price": price}
            request = made(await api.post(REQUESTS, **body, lines=[line]))
            assert (request["origin"], request["source"]) == ("source", named)
            request = made(
                await api.post(_act(request["id"], "submit"), version=request["version"])
            )
            await office.decide(client, first)
            status = (await office.reload(PurchaseRequest, uuid.UUID(request["id"]))).status
            return request["budget_check"], status

        assert await sent("500") == ("within_budget", "approved")
        assert await sent("501") == ("over_budget", "in_review")
        assert await sent("501", "USD") == ("not_checked", "approved")
        assert len(asked) == 3
        # Without a total there is nothing to ask.
        assert await sent(None) == ("not_checked", "approved")
        assert len(asked) == 3
        other = {"type": "procurement.job", "id": str(uuid.uuid7())}
        line = {"description": "x", "unit_id": unit_id, "quantity": "1"}
        refused = await api.post(
            REQUESTS, title="x", currency_code="EGP", source=other, lines=[line]
        )
        assert field_errors(refused) == {("source", "invalid_reference")}
