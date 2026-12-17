"""The CRM in global search: what the caller's own lists would show (D-094)."""

import uuid

import httpx

from app.modules.crm.permissions import VIEW
from app.modules.crm.tests.support import SalesOffice, reach_of
from tests.support.access import Caller


async def found(client: httpx.AsyncClient, caller: Caller, term: str) -> list[uuid.UUID]:
    response = await client.get("/api/v1/search", params={"q": term}, headers=caller.headers)
    assert response.status_code == 200, response.text
    return [uuid.UUID(item["entity_id"]) for item in response.json()["items"]]


async def test_finds_a_customer_by_name_number_and_tax_number(
    client: httpx.AsyncClient, office: SalesOffice, reader: Caller
) -> None:
    customer_id = await office.customer(
        await office.person(), name_ar="شركة الأهرام", tax_registration_no="SYN-778"
    )
    for term in ("الاهرام", "SYN-778", "CUS-TEST"):
        assert await found(client, reader, term) == [customer_id], term


async def test_finds_leads_and_opportunities(
    client: httpx.AsyncClient, office: SalesOffice, reader: Caller
) -> None:
    owner = await office.person()
    lead_id = await office.lead(owner, subject="Zeta pumps", contact_name="Omega")
    opportunity_id = await office.opportunity(owner, title="Zeta panels")
    assert set(await found(client, reader, "zeta")) == {lead_id, opportunity_id}
    assert await found(client, reader, "omega") == [lead_id]


async def test_finds_only_what_the_caller_sees(
    client: httpx.AsyncClient, office: SalesOffice
) -> None:
    engineer, colleague, outsider = [await office.person() for _ in range(3)]
    mine = await office.customer(engineer, name_en="Zeta one")
    await office.customer(colleague, name_en="Zeta two")
    caller = office.caller(engineer, VIEW, over=reach_of(engineer))
    assert await found(client, caller, "zeta") == [mine]
    assert await found(client, office.caller(outsider), "zeta") == []
