"""Database rules of the CRM's tables (DATABASE_SCHEMA §17)."""

import uuid
from datetime import date
from typing import Any

import pytest

from app.modules.crm.models import (
    CrmActivity,
    Customer,
    CustomerContact,
    CustomerRating,
    CustomerSegment,
    Lead,
    LostReason,
    Opportunity,
    OpportunityStageChange,
    PipelineStage,
)
from app.modules.crm.tests.support import LONG_AGO, SalesOffice, worth
from tests.support.constraints import violated_constraint


async def customer_row(office: SalesOffice, **values: Any) -> Customer:
    """A customer that nothing is wrong with, but for `values`."""
    template = await office.session.get_one(
        Customer, await office.customer(await office.person(), number="CUS-TEST-TAKEN")
    )
    defaults = {
        "number": "CUS-TEST-NEW",
        "kind": "company",
        "name_en": "Synthetic",
        "owner_user_id": template.owner_user_id,
        "finance_partner_id": template.finance_partner_id,
    }
    return Customer(**office.ids(), **(defaults | values))


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"name_en": None}, "ck_customers_name_present"),
        ({"kind": "government"}, "ck_customers_kind"),
        ({"status": "lost"}, "ck_customers_status"),
        ({"notes": "x" * 4001}, "ck_customers_notes_length"),
        ({"number": "CUS-TEST-TAKEN"}, "uq_customers_organization_id_number"),
        ({"owner_user_id": uuid.uuid7()}, "fk_customers_owner_user_id_users"),
        ({"country_code": "ZZ"}, "fk_customers_country_code_countries"),
    ],
)
async def test_customer_rules(office: SalesOffice, values: dict[str, Any], constraint: str) -> None:
    record = await customer_row(office, **values)
    assert await violated_constraint(office.session, record) == constraint


async def test_a_customer_refers_only_to_its_own_organization(
    office: SalesOffice, elsewhere: SalesOffice
) -> None:
    theirs = await elsewhere.session.get_one(
        Customer, await elsewhere.customer(await elsewhere.person())
    )
    foreign = {
        "segment_id": await elsewhere.entry(),
        "finance_partner_id": theirs.finance_partner_id,
    }
    record = await customer_row(office)
    for column, value in foreign.items():
        values = {"id": uuid.uuid7(), column: value}
        bad = Customer(
            **{
                name: getattr(record, name)
                for name in ("number", "kind", "name_en", "owner_user_id", "finance_partner_id")
            }
            | office.ids()
            | values
        )
        name = await violated_constraint(office.session, bad)
        assert name.startswith(f"fk_customers_organization_id_{column}"), name


async def test_contact_and_rating_rules(office: SalesOffice, elsewhere: SalesOffice) -> None:
    customer_id = await office.customer(await office.person())
    theirs = await elsewhere.customer(await elsewhere.person())
    await office.contact(customer_id, is_primary=True)

    async def broken(model: type[CustomerContact] | type[CustomerRating], **values: Any) -> str:
        return await violated_constraint(office.session, model(**office.ids(), **values))

    person = {"customer_id": customer_id, "name": "Synthetic"}
    answer = {"customer_id": customer_id, "score": 3, "rated_on": date(2026, 12, 1)}
    assert await broken(CustomerContact, **person, is_primary=True) == (
        "uq_customer_contacts_primary"
    )
    assert await broken(CustomerContact, **person, is_primary=True, active=False) == (
        "ck_customer_contacts_primary_is_active"
    )
    assert await broken(CustomerRating, **(answer | {"score": 0})) == (
        "ck_customer_ratings_score_range"
    )
    for model, values in ((CustomerContact, person), (CustomerRating, answer)):
        name = await broken(model, **(values | {"customer_id": theirs}))
        assert name.startswith("fk_customer_"), name


async def test_list_entry_rules(office: SalesOffice) -> None:
    await office.entry(name_en="Factories", name_ar="مصانع")

    async def broken(**values: Any) -> str:
        return await violated_constraint(office.session, CustomerSegment(**office.ids(), **values))

    assert await broken() == "ck_customer_segments_name_present"
    for column, value in (("name_en", "Factories"), ("name_ar", "مصانع")):
        assert await broken(**{column: value}) == (f"uq_customer_segments_organization_id_{column}")


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"probability": 101}, "ck_pipeline_stages_probability_of_outcome"),
        ({"outcome": "won", "probability": 90}, "ck_pipeline_stages_probability_of_outcome"),
        ({"outcome": "lost", "probability": 1}, "ck_pipeline_stages_probability_of_outcome"),
        ({"outcome": "maybe"}, "ck_pipeline_stages_outcome"),
        ({"name_en": None}, "ck_pipeline_stages_name_present"),
    ],
)
async def test_stage_rules(office: SalesOffice, values: dict[str, Any], constraint: str) -> None:
    defaults = {"name_en": "Synthetic", "outcome": "open", "position": 1, "probability": 10}
    record = PipelineStage(**office.ids(), **(defaults | values))
    assert await violated_constraint(office.session, record) == constraint


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"company_name": None}, "ck_leads_somebody"),
        ({"status": "lost"}, "ck_leads_status"),
        ({"status": "qualified"}, "ck_leads_qualified_has_customer"),
        ({"status": "disqualified"}, "ck_leads_disqualified_has_reason"),
        ({"disqualified_reason": "Synthetic"}, "ck_leads_disqualified_has_reason"),
        ({"currency_code": "EGP"}, "ck_leads_value_has_currency"),
        (worth("-1"), "ck_leads_value_not_negative"),
        ({"notes": "x" * 4001}, "ck_leads_notes_length"),
    ],
)
async def test_lead_rules(office: SalesOffice, values: dict[str, Any], constraint: str) -> None:
    owner = await office.person()
    defaults = {
        "number": "LEAD-TEST",
        "subject": "Synthetic",
        "company_name": "Synthetic",
        "owner_user_id": owner.user_id,
    }
    record = Lead(**office.ids(), **(defaults | values))
    assert await violated_constraint(office.session, record) == constraint


async def test_opportunity_rules(office: SalesOffice, elsewhere: SalesOffice) -> None:
    owner, stages = await office.person(), await office.stages()
    customer_id, other = await office.customer(owner), await office.customer(owner)
    lead_id = await office.lead(owner)
    await office.opportunity(owner, customer_id=customer_id, lead_id=lead_id)
    defaults = {
        "number": "OPP-TEST",
        "title": "Synthetic",
        "customer_id": customer_id,
        "owner_user_id": owner.user_id,
        "stage_id": stages["New lead"],
        "outcome": "open",
        "probability": 10,
    }
    lost = {"stage_id": stages["Lost"], "outcome": "lost", "closed_at": LONG_AGO}
    reason = {"lost_reason_id": await office.entry(LostReason)}
    stage_key = "fk_opportunities_organization_id_stage_id_outcome_pipeline_stages"
    cases: list[tuple[dict[str, Any], str]] = [
        ({"outcome": "won", "closed_at": LONG_AGO}, stage_key),
        ({"stage_id": (await elsewhere.stages())["New lead"]}, stage_key),
        (lost, "ck_opportunities_lost_has_reason"),
        (reason, "ck_opportunities_lost_has_reason"),
        ({"closed_at": LONG_AGO}, "ck_opportunities_closed_has_time"),
        ({"probability": 101}, "ck_opportunities_probability_range"),
        ({"currency_code": "EGP"}, "ck_opportunities_value_has_currency"),
        ({"lead_id": lead_id}, "uq_opportunities_organization_id_lead_id"),
        (
            {"contact_id": await office.contact(other)},
            "fk_opportunities_organization_id_customer_id_contact_id_customer_contacts",
        ),
    ]
    for values, constraint in cases:
        record = Opportunity(**office.ids(), **(defaults | values))
        name = await violated_constraint(office.session, record)
        assert constraint.startswith(name[:50]), (name, constraint)


async def test_a_step_leads_to_another_stage(office: SalesOffice) -> None:
    stage_id = (await office.stages())["Won"]
    step = OpportunityStageChange(
        **office.ids(),
        opportunity_id=await office.opportunity(await office.person()),
        from_stage_id=stage_id,
        to_stage_id=stage_id,
    )
    name = await violated_constraint(office.session, step)
    assert name == "ck_opportunity_stage_changes_another_stage"


async def test_activity_rules(office: SalesOffice) -> None:
    owner = await office.person()
    customer_id, lead_id = await office.customer(owner), await office.lead(owner)
    opportunity_id = await office.opportunity(owner)
    defaults = {
        "kind": "call",
        "subject": "Synthetic",
        "scheduled_at": LONG_AGO,
        "owner_user_id": owner.user_id,
        "customer_id": customer_id,
    }
    cases: list[tuple[dict[str, Any], str]] = [
        ({"customer_id": None}, "ck_crm_activities_with_somebody"),
        (
            {"customer_id": None, "lead_id": lead_id, "opportunity_id": opportunity_id},
            "ck_crm_activities_of_a_customer",
        ),
        ({"kind": "dream"}, "ck_crm_activities_kind"),
        ({"status": "done"}, "ck_crm_activities_done_has_time"),
        ({"done_at": LONG_AGO}, "ck_crm_activities_done_has_time"),
        ({"remind_minutes_before": 20161}, "ck_crm_activities_remind_minutes_before_range"),
        (
            {"opportunity_id": opportunity_id},
            "fk_crm_activities_organization_id_customer_id_opportunity_id_opportunities",
        ),
    ]
    for values, constraint in cases:
        record = CrmActivity(**office.ids(), **(defaults | values))
        name = await violated_constraint(office.session, record)
        assert constraint.startswith(name[:50]), (name, constraint)
