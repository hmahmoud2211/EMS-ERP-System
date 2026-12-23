"""Workflow A, steps 1 to 7 (BUSINESS_WORKFLOWS §2): from a lead to a signed contract.

Everybody acts over the API, as the people would. A sales engineer qualifies a lead, prices the
quotation, sends it for approval, and records the customer's answer; the sales manager approves the
quotation, and the general manager the contract. Neither approves what they prepared (SoD-07).
Nothing is typed twice: the contract takes what the customer accepted. Everything is synthetic.
"""

import uuid
from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any, Final

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.access.tests.factories import AccessFactories
from app.modules.approvals.tests.support import Person, Staff, approval_of, assignees
from app.modules.contracts.tests.support import MODULES, Contracting, switched_on
from app.modules.crm.tests.support import LEADS, OPPORTUNITIES, SalesOffice
from app.modules.sales.tests.support import QUOTATIONS, Quoting, decide
from app.modules.tenders.tests.support import Tendering
from tests.support.access import Caller, GrantTable
from tests.support.api import error_code, field_errors
from tests.support.http import module_client

CONTRACTS: Final = "/api/v1/contracts"
ENGINEER_PERMISSIONS: Final = (
    *("crm.view", "crm.create", "crm.update"),
    *("sales.view", "sales.create", "sales.update", "sales.quotations.cost_view"),
    *("contracts.view", "contracts.create", "contracts.update", "contracts.financials.view"),
)
LINE: Final = {
    "kind": "equipment",
    "description": "Synthetic BMS controller",
    "unit": "pcs",
    "quantity": "10",
    "unit_price": "1500",
    "unit_cost": "900",
}


def in_days(count: int) -> str:
    return (datetime.now(UTC).date() + timedelta(days=count)).isoformat()


@dataclass
class Sale:
    """One organization's sales office, with who sells and who approves."""

    client: httpx.AsyncClient
    contracting: Contracting
    engineer: Caller
    sales_manager: Person
    general_manager: Person

    @property
    def session(self) -> AsyncSession:
        return self.contracting.session

    async def send(self, method: str, url: str, body: dict[str, Any] | None = None) -> Any:
        """As the sales engineer."""
        response = await self.client.request(method, url, headers=self.engineer.headers, json=body)
        assert response.is_success, response.text
        return response.json()

    async def act(self, url: str, read: Any, action: str, **body: Any) -> Any:
        """An action at the version last read; accepting carries a key of its own."""
        headers = self.engineer.headers
        if action == "accept":
            headers = headers | {"Idempotency-Key": str(uuid.uuid7())}
        response = await self.client.post(
            f"{url}/{read['id']}/actions/{action}",
            headers=headers,
            json={"version": read["version"]} | body,
        )
        assert response.is_success, response.text
        return response.json()


@pytest.fixture
async def sale(settings: Settings, db_session: AsyncSession) -> AsyncIterator[Sale]:
    factories, grants = AccessFactories(), GrantTable()
    records = await factories.organization_with_access(db_session)
    office = SalesOffice(db_session, Staff(db_session, factories, records), grants)
    contracting = Contracting(Tendering(Quoting(office)))
    async with module_client(settings, db_session, grants, *MODULES, extend=switched_on) as client:
        await office.stages()
        sales_manager, general_manager = await office.person(), await office.person()
        await contracting.quoting.approved_by(sales_manager)
        await contracting.approved_by(general_manager)
        engineer = office.caller(await office.person(), *ENGINEER_PERMISSIONS)
        yield Sale(client, contracting, engineer, sales_manager, general_manager)


async def test_a_lead_becomes_a_signed_contract(sale: Sale) -> None:
    customer_id, opportunity = await qualified_lead(sale)
    quotation = await priced_quotation(sale, customer_id, opportunity)
    # Nothing becomes a contract before the customer accepts it.
    early = await sale.client.post(
        CONTRACTS, json={"quotation_id": quotation["id"]}, headers=sale.engineer.headers
    )
    assert {name for name, _ in field_errors(early)} == {"quotation_id"}
    await approved_and_accepted(sale, quotation, opportunity)
    contract = await converted(sale, quotation["id"], customer_id)
    await approved_and_signed(sale, contract)


async def qualified_lead(sale: Sale) -> tuple[str, Any]:
    """A1: the lead, qualified into a customer, a contact, and an opportunity."""
    lead = await sale.send(
        "POST",
        LEADS,
        {
            "subject": "Synthetic hospital BMS",
            "company_name": "Synthetic Hospital (test data)",
            "contact_name": "Synthetic Engineer",
            "email": "engineer@hospital.example",
        },
    )
    qualified = await sale.act(LEADS, lead, "qualify", expected_close_on=in_days(60))
    opportunity = await sale.send("GET", f"{OPPORTUNITIES}/{qualified['opportunity']['id']}")
    return qualified["customer"]["id"], opportunity


async def priced_quotation(sale: Sale, customer_id: str, opportunity: Any) -> Any:
    """A2: the quotation for that opportunity, priced and costed line by line."""
    opened = {"customer_id": customer_id, "opportunity_id": opportunity["id"]}
    terms = {"title": "Synthetic BMS upgrade", "currency_code": "EGP", "valid_until": in_days(30)}
    quotation = await sale.send("POST", QUOTATIONS, opened | terms)
    url = f"{QUOTATIONS}/{quotation['id']}"
    priced = await sale.send("POST", f"{url}/sections", {"title": "Synthetic controls"})
    section_id = priced["revision"]["sections"][0]["id"]
    priced = await sale.send("POST", f"{url}/lines", {"section_id": section_id} | LINE)
    assert priced["total"] == {"amount": "15000.0000", "currency": "EGP"}
    assert priced["revision"]["cost_total"] == "9000.0000"
    return priced


async def approved_and_accepted(sale: Sale, quotation: Any, opportunity: Any) -> None:
    """A3 to A5: approved by the sales manager, not by whoever sent it, and locked; then sent and
    accepted, and the opportunity won in the CRM."""
    submitted = await sale.act(QUOTATIONS, quotation, "submit")
    assert submitted["status"] == "in_review"
    instance = await approval_of(sale.session, submitted["id"])
    assert await assignees(sale.session, instance.id) == [sale.sales_manager.user_id]
    approved = await decide(sale.client, sale.contracting.quoting, sale.sales_manager, "approve")
    assert approved.status_code == 200, approved.text
    url = f"{QUOTATIONS}/{quotation['id']}"
    quotation = await sale.send("GET", url)
    assert quotation["status"] == "approved"
    line = quotation["revision"]["sections"][0]["lines"][0]
    locked = await sale.client.patch(
        f"{url}/lines/{line['id']}",
        json={"version": line["version"], "quantity": "20"},
        headers=sale.engineer.headers,
    )
    assert error_code(locked) == (409, "sales.revision_locked")
    sent = await sale.act(QUOTATIONS, quotation, "send")
    accepted = await sale.act(QUOTATIONS, sent, "accept")
    assert accepted["status"] == "accepted"
    stages = await sale.contracting.office.stages()
    won = await sale.act(OPPORTUNITIES, opportunity, "move", stage_id=str(stages["Won"]))
    assert won["stage"]["outcome"] == "won"


async def converted(sale: Sale, quotation_id: str, customer_id: str) -> Any:
    """A6: the contract, from what was accepted, once."""
    contract = await sale.send("POST", CONTRACTS, {"quotation_id": quotation_id})
    assert (contract["status"], contract["value"]) == (
        "draft",
        {"amount": "15000.0000", "currency": "EGP"},
    )
    assert contract["customer"]["id"] == customer_id
    assert contract["source"]["quotation_id"] == quotation_id
    again = await sale.client.post(
        CONTRACTS, json={"quotation_id": quotation_id}, headers=sale.engineer.headers
    )
    assert error_code(again) == (409, "contracts.already_converted")
    return contract


async def approved_and_signed(sale: Sale, contract: Any) -> None:
    """A7: milestones that come to its value, approved by the general manager, then signed."""
    url = f"{CONTRACTS}/{contract['id']}"
    for title, amount in (("Synthetic delivery", "6000"), ("Synthetic handover", "9000")):
        body = {"title": title, "amount": amount, "due_on": in_days(90)}
        contract = await sale.send("POST", f"{url}/milestones", body)
    dated = {"starts_on": in_days(0), "ends_on": in_days(365)}
    contract = await sale.send("PATCH", url, {"version": contract["version"]} | dated)
    submitted = await sale.act(CONTRACTS, contract, "submit")
    assert submitted["status"] == "in_review"
    instance = await approval_of(sale.session, submitted["id"])
    assert await assignees(sale.session, instance.id) == [sale.general_manager.user_id]
    decided = await decide(sale.client, sale.contracting.quoting, sale.general_manager, "approve")
    assert decided.status_code == 200, decided.text
    contract = await sale.send("GET", url)
    assert contract["status"] == "approved"
    signed = await sale.act(CONTRACTS, contract, "sign")
    assert signed["status"] == "active"
