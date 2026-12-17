"""A lead that is worth pursuing becomes a customer with an opportunity (BUSINESS_WORKFLOWS, A1)."""

import uuid
from decimal import Decimal
from typing import Any

import httpx

from app.modules.crm.models import (
    CrmActivity,
    Customer,
    CustomerContact,
    Lead,
    LeadSource,
    Opportunity,
)
from app.modules.crm.permissions import CREATE, VIEW
from app.modules.crm.tests.support import LEADS, SalesOffice, reach_of, worth
from tests.support.access import Caller
from tests.support.api import error_code, field_errors


async def qualify(
    client: httpx.AsyncClient, caller: Caller, lead_id: uuid.UUID, **body: Any
) -> httpx.Response:
    url = f"{LEADS}/{lead_id}/actions/qualify"
    return await client.post(url, json={"version": 1} | body, headers=caller.headers)


async def test_becomes_a_customer_with_a_contact_and_an_opportunity(
    client: httpx.AsyncClient, office: SalesOffice, manager: Caller
) -> None:
    stages, owner = await office.stages(), await office.person()
    source_id = await office.entry(LeadSource, active=False)
    lead_id = await office.lead(
        owner,
        subject="A control room",
        company_name="شركة تجريبية",
        contact_name="Synthetic Person",
        email="person@lead.example",
        phone="0100 000 0003",
        city="Cairo",
        notes="Soon.",
        source_id=source_id,
        **worth("90000"),
    )
    activity_id = await office.activity(owner, lead_id=lead_id)
    response = await qualify(client, manager, lead_id, expected_close_on="2027-03-01")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "qualified"
    [customer] = await office.all(Customer)
    assert (customer.kind, customer.name_en, customer.name_ar) == ("company", None, "شركة تجريبية")
    assert (customer.owner_user_id, customer.city, customer.email) == (owner.user_id, "Cairo", None)
    assert body["customer"]["id"] == str(customer.id)
    [contact] = await office.all(CustomerContact)
    assert (contact.name, contact.email, contact.mobile, contact.is_primary) == (
        *("Synthetic Person", "person@lead.example", "0100 000 0003"),
        True,
    )
    [opportunity] = await office.all(Opportunity)
    assert body["opportunity"]["id"] == str(opportunity.id)
    assert (opportunity.title, opportunity.description) == ("A control room", "Soon.")
    assert (opportunity.stage_id, opportunity.probability) == (stages["New lead"], Decimal(10))
    assert (opportunity.contact_id, opportunity.source_id) == (contact.id, source_id)
    assert (opportunity.estimated_value, opportunity.currency_code) == (Decimal(90000), "EGP")
    assert (opportunity.owner_user_id, opportunity.version) == (owner.user_id, 1)
    activity = await office.reload(CrmActivity, activity_id)
    assert activity is not None
    assert (activity.customer_id, activity.opportunity_id) == (customer.id, opportunity.id)
    assert activity.version == 1


async def test_happens_once(
    client: httpx.AsyncClient, office: SalesOffice, manager: Caller
) -> None:
    await office.stages()
    lead_id = await office.lead(await office.person())
    assert (await qualify(client, manager, lead_id)).status_code == 200
    again = await qualify(client, manager, lead_id, version=2)
    assert error_code(again) == (409, "invalid_state_transition")
    assert len(await office.all(Opportunity)) == 1


async def test_a_person_is_a_customer_without_a_contact(
    client: httpx.AsyncClient, office: SalesOffice, manager: Caller
) -> None:
    await office.stages()
    who = {"company_name": None, "contact_name": "Synthetic Person", "phone": "0100 000 0004"}
    lead_id = await office.lead(await office.person(), **who)
    assert (await qualify(client, manager, lead_id)).status_code == 200
    [customer] = await office.all(Customer)
    assert (customer.kind, customer.name_en, customer.phone) == (
        *("individual", "Synthetic Person"),
        "0100 000 0004",
    )
    assert await office.all(CustomerContact) == []


async def test_says_who_has_the_name_already(
    client: httpx.AsyncClient, office: SalesOffice, manager: Caller
) -> None:
    """Nothing is left behind, and the caller chooses: that customer, or another of its name."""
    await office.stages()
    owner = await office.person()
    known = await office.customer(owner, name_en="Synthetic Water")
    lead_id = await office.lead(owner, company_name="synthetic water")
    refused = await qualify(client, manager, lead_id)
    assert error_code(refused) == (409, "crm.customer_exists")
    await office.session.rollback()
    assert (await office.all(Opportunity), len(await office.all(Customer))) == ([], 1)
    chosen = await qualify(client, manager, lead_id, customer_id=str(known))
    assert chosen.json()["customer"]["id"] == str(known)
    other = await office.lead(owner, company_name="Synthetic Water")
    assert (await qualify(client, manager, other, allow_same_name=True)).status_code == 200
    assert len(await office.all(Customer)) == 2


async def test_takes_the_contact_the_customer_has(
    client: httpx.AsyncClient, office: SalesOffice, manager: Caller
) -> None:
    await office.stages()
    owner = await office.person()
    customer_id = await office.customer(owner)
    known = await office.contact(customer_id, name="Synthetic Person", is_primary=True)
    for name, count in (("SYNTHETIC PERSON", 1), ("Somebody Else", 2)):
        lead_id = await office.lead(owner, contact_name=name, customer_id=customer_id)
        assert (await qualify(client, manager, lead_id)).status_code == 200
        assert len(await office.all(CustomerContact)) == count
    contacts = {each.name: each for each in await office.all(CustomerContact)}
    assert not contacts["Somebody Else"].is_primary
    opportunities = await office.all(Opportunity)
    assert {each.contact_id for each in opportunities} == {known, contacts["Somebody Else"].id}


async def test_starts_at_the_stage_chosen_with_its_own_title(
    client: httpx.AsyncClient, office: SalesOffice, manager: Caller
) -> None:
    stages, owner = await office.stages(), await office.person()
    lead_id = await office.lead(owner)
    won = await qualify(client, manager, lead_id, stage_id=str(stages["Won"]))
    assert field_errors(won) == {("stage_id", "invalid_choice")}
    await office.session.rollback()
    chosen = {"stage_id": str(stages["Qualified"]), "title": "Its own"}
    assert (await qualify(client, manager, lead_id, **chosen)).status_code == 200
    [opportunity] = await office.all(Opportunity)
    assert (opportunity.title, opportunity.probability) == ("Its own", Decimal(40))


async def test_whoever_adds_records_for_its_owner_may_qualify_it(
    client: httpx.AsyncClient, office: SalesOffice
) -> None:
    """Also without changing the customer it is for: then the lead alone names its contact."""
    await office.stages()
    engineer, manager = await office.person(), await office.person()
    caller = office.caller(engineer, VIEW)
    office.caller(engineer, CREATE, over=reach_of(engineer))
    theirs = await office.customer(manager)
    mine = await office.lead(engineer, contact_name="Somebody", customer_id=theirs)
    assert (await qualify(client, caller, mine)).status_code == 200
    assert await office.all(CustomerContact) == []
    somebody_elses = await office.lead(manager)
    refused = await qualify(client, caller, somebody_elses)
    assert error_code(refused) == (403, "permission_denied")
    lead = await office.reload(Lead, somebody_elses)
    assert lead is not None
    assert lead.status == "new"
