"""A project's budget against what was ordered, came, and was posted (ACCOUNTING_RULES §6, D-137):
each amount counted once, at every step."""

import uuid
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

import httpx
import pytest

from app.modules.finance.interface import analytic_costs
from app.modules.finance.tests.support import Books, Ledger, Line, open_ledger
from app.modules.organizations.tests.factories import StructureFactories
from app.modules.procurement.tests.support import PurchasingOffice
from app.modules.projects.models import PROJECT, Project
from app.modules.projects.services.spending import project_budget
from app.modules.projects.tests.support import PROJECTS, Delivery, today
from app.shared.services.record_sources import BudgetQuestion, BudgetStanding
from tests.support.access import Caller


@dataclass
class Site:
    """A project with an approved budget of 1000.00 EGP, and those who buy and post for it."""

    client: httpx.AsyncClient
    caller: Caller
    delivery: Delivery
    buying: PurchasingOffice
    project_id: uuid.UUID
    buyer_id: uuid.UUID
    approver_id: uuid.UUID
    supplier_id: uuid.UUID

    async def request(self, **values: Any) -> uuid.UUID:
        source: dict[str, Any] = {"source_type": PROJECT, "source_id": self.project_id}
        return await self.buying.request(
            self.buyer_id, quantities=(10,), status="approved", **(source | values)
        )

    async def order(self, request_id: uuid.UUID, price: str, **values: Any) -> uuid.UUID:
        """Ten at the price, sent to the supplier."""
        defaults = {"status": "sent", "approved_by_id": self.approver_id}
        return await self.buying.order(
            request_id, self.supplier_id, self.buyer_id, (10, price), **(defaults | values)
        )

    async def read(self) -> dict[str, Any]:
        url = f"{PROJECTS}/{self.project_id}/budget"
        response = await self.client.get(url, headers=self.caller.headers)
        assert response.status_code == 200, response.text
        read: dict[str, Any] = response.json()
        return read

    async def figures(self) -> tuple[Decimal, ...]:
        """Committed, received, actual, and remaining."""
        read = await self.read()
        names = ("committed", "received", "actual", "remaining")
        return tuple(Decimal(read[name]["amount"]) for name in names)

    async def standing(
        self, amount: str, currency: str = "EGP", request_id: uuid.UUID | None = None
    ) -> BudgetStanding | None:
        return await project_budget(
            self.delivery.session,
            BudgetQuestion(
                organization_id=self.delivery.organization_id,
                source_id=self.project_id,
                request_id=request_id or uuid.uuid7(),
                amount=Decimal(amount),
                currency_code=currency,
            ),
        )


@pytest.fixture
async def site(client: httpx.AsyncClient, delivery: Delivery, manager: Caller) -> Site:
    office = delivery.office
    buying = PurchasingOffice(office.session, office.staff, office.grants)
    project_id = await delivery.project(await delivery.person())
    await delivery.budget(project_id, "approved")
    return Site(
        client,
        manager,
        delivery,
        buying,
        project_id,
        (await delivery.person()).user_id,
        (await delivery.person()).user_id,
        await buying.approved_supplier(),
    )


@pytest.fixture
async def ledger(delivery: Delivery) -> Ledger:
    office = delivery.office
    return await open_ledger(
        Books(office.session, office.staff.records, office.grants, StructureFactories())
    )


def _money(*amounts: int) -> tuple[Decimal, ...]:
    return tuple(Decimal(each) for each in amounts)


async def test_each_amount_is_counted_once_from_the_order_to_the_delivery(site: Site) -> None:
    assert await site.figures() == _money(0, 0, 0, 1000)
    request_id = await site.request()
    assert await site.figures() == _money(0, 0, 0, 1000)
    order_id = await site.order(request_id, "30.00", delivery_cost=Decimal(50))
    assert await site.figures() == _money(350, 0, 0, 650)
    await site.buying.goods_receipt(order_id, site.buyer_id, quantity=4)
    assert await site.figures() == _money(230, 120, 0, 650)


@pytest.mark.parametrize("status", ["received", "billed", "closed"])
async def test_an_order_that_is_over_counts_what_came(site: Site, status: str) -> None:
    """All of it with its delivery, or only the part that came before it was closed."""
    order_id = await site.order(await site.request(), "30.00", delivery_cost=Decimal(50))
    part = status == "closed"
    await site.buying.goods_receipt(order_id, site.buyer_id, quantity=4 if part else 10)
    await site.buying.finish(order_id, status)
    came = 120 if part else 350
    assert await site.figures() == _money(0, came, 0, 1000 - came)


async def test_only_approved_orders_of_the_project_count(site: Site) -> None:
    department = await site.buying.request(site.buyer_id, quantities=(10,), status="approved")
    await site.order(department, "30.00")
    other = await site.delivery.project(await site.delivery.person())
    await site.order(await site.request(source_id=other), "30.00")
    await site.order(await site.request(), "30.00", status="draft", approved_by_id=None)
    assert await site.figures() == _money(0, 0, 0, 1000)


async def test_the_ledger_counts_the_projects_costs_alone(site: Site, ledger: Ledger) -> None:
    project = await site.delivery.session.get_one(Project, site.project_id)
    account_id, books = project.analytic_account_id, ledger.books
    mine = {"analytic_account_id": account_id}

    def cost(amount: str, **details: Any) -> list[Line]:
        return [
            Line(ledger.expense_id, amount, details=details),
            Line(ledger.bank_id, f"-{amount}", details=details),
        ]

    await books.posted(ledger.journal_id, cost("200.00", **mine))
    await books.posted(ledger.journal_id, cost("55.00"))
    await books.draft(ledger.journal_id, cost("44.00", **mine))
    assert await site.figures() == _money(0, 0, 200, 800)
    # What the customer pays for the project is no cost of it.
    await books.posted(
        ledger.journal_id,
        [
            Line(ledger.bank_id, "500.00", details=mine),
            Line(ledger.capital_id, "-500.00", details=mine),
        ],
    )
    assert await analytic_costs(
        site.delivery.session, site.delivery.organization_id, account_id
    ) == Decimal(200)


async def test_no_exchange_rate_is_guessed(site: Site, ledger: Ledger) -> None:
    await site.order(await site.request(), "10.00", currency_code="USD")
    read = await site.read()
    assert (read["committed"], read["received"], read["remaining"]) == (None, None, None)
    assert read["missing_rates"] == ["USD"]
    assert await site.standing("1") is None
    await ledger.books.rate("USD", "5", today())
    assert await site.figures() == _money(500, 0, 0, 500)


async def test_overspending_shows_below_zero(site: Site) -> None:
    await site.order(await site.request(), "130.00")
    assert await site.figures() == _money(1300, 0, 0, -300)


async def test_a_purchase_is_within_the_budget_or_over_it(site: Site, ledger: Ledger) -> None:
    request_id = await site.request()
    await site.order(request_id, "30.00")
    assert await site.standing("700.00") == BudgetStanding.WITHIN_BUDGET
    assert await site.standing("700.01") == BudgetStanding.OVER_BUDGET
    # Its own orders are left out, so that they don't count against it twice.
    assert await site.standing("1000.00", request_id=request_id) == BudgetStanding.WITHIN_BUDGET
    assert await site.standing("1", "USD") is None
    await ledger.books.rate("USD", "50", today())
    assert await site.standing("14", "USD") == BudgetStanding.WITHIN_BUDGET
    assert await site.standing("14.01", "USD") == BudgetStanding.OVER_BUDGET


async def test_a_project_without_an_approved_budget_is_not_checked(site: Site) -> None:
    site.project_id = await site.delivery.project(await site.delivery.person())
    await site.delivery.budget(site.project_id)
    assert await site.standing("1") is None
    read = await site.read()
    assert (read["approved"], read["remaining"]) == (None, None)
    assert read["committed"]["amount"] == "0"
