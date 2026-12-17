"""The synthetic sales team's customers, leads, opportunities, and activities (D-124). Each record
is made as its owner, so that nobody is notified of what the seed gives them. The stages and the
reasons for losing are those that every organization starts with."""

import uuid
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from functools import partial
from typing import Any

from sqlalchemy import select

from app.cli.runtime import Operator
from app.cli.seed.crm_data import (
    CUSTOMERS,
    DEALS,
    ENQUIRIES,
    PLANS,
    SEGMENTS,
    Buyer,
    Deal,
    Enquiry,
    Plan,
)
from app.cli.seed.data import EMAIL_DOMAIN
from app.cli.seed.seeding import Seeding
from app.modules.crm import permissions
from app.modules.crm.enums import StageOutcome
from app.modules.crm.models import (
    CrmActivity,
    Customer,
    CustomerContact,
    CustomerSegment,
    Lead,
    LostReason,
    Opportunity,
    PipelineStage,
)
from app.modules.crm.schemas.activities import ActivityCreate
from app.modules.crm.schemas.catalogs import CatalogCreate
from app.modules.crm.schemas.contacts import ContactCreate
from app.modules.crm.schemas.customers import CustomerCreate
from app.modules.crm.schemas.leads import LeadCreate
from app.modules.crm.schemas.opportunities import OpportunityCreate, OpportunityMove
from app.modules.crm.services.access import CrmDesk
from app.modules.crm.services.activities import ActivityService
from app.modules.crm.services.catalogs import CatalogService
from app.modules.crm.services.contacts import ContactService
from app.modules.crm.services.customers import CustomerService
from app.modules.crm.services.leads import LeadService
from app.modules.crm.services.opportunities import OpportunityService

MORNING = time(8, tzinfo=UTC)


async def seed_crm(seeding: Seeding) -> None:
    access = seeding.access(permissions.PIPELINE_MANAGE)
    segments = CatalogService(seeding.session, access, CustomerSegment)
    for name_en, name_ar in SEGMENTS:
        create = partial(segments.create, CatalogCreate(name_en=name_en, name_ar=name_ar))
        await seeding.ensure("segments", name_en, CustomerSegment, create, by="name_en")
    for buyer in CUSTOMERS:
        create_customer = partial(_customer, seeding, buyer)
        await seeding.ensure("customers", buyer.name_en, Customer, create_customer, by="name_en")
        create_contact = partial(_contact, seeding, buyer)
        await seeding.ensure("contacts", buyer.contact, CustomerContact, create_contact, by="name")
    for deal in DEALS:
        create_deal = partial(_opportunity, seeding, deal)
        await seeding.ensure("opportunities", deal.title, Opportunity, create_deal, by="title")
    for enquiry in ENQUIRIES:
        create_lead = partial(_lead, seeding, enquiry)
        await seeding.ensure("leads", enquiry.subject, Lead, create_lead, by="subject")
    for plan in PLANS:
        create_plan = partial(_activity, seeding, plan)
        await seeding.ensure("activities", plan.subject, CrmActivity, create_plan, by="subject")


def _desk(seeding: Seeding, owner: str) -> CrmDesk:
    """The owner's, with the authority of the seed."""
    caller = Operator(seeding.ids[f"{owner}@{EMAIL_DOMAIN}"])
    access = caller.access(seeding.organization_id, permissions.CREATE)
    return CrmDesk(seeding.session, seeding.runtime.registry, access)


async def _customer(seeding: Seeding, buyer: Buyer) -> Customer:
    payload = CustomerCreate(
        name_en=buyer.name_en,
        name_ar=buyer.name_ar,
        segment_id=seeding.ids[buyer.segment],
        city=buyer.city,
        country_code="EG",
        email=f"{_mailbox(buyer.name_en)}@{EMAIL_DOMAIN}",
    )
    return await CustomerService(_desk(seeding, buyer.owner)).create(payload)


async def _contact(seeding: Seeding, buyer: Buyer) -> CustomerContact:
    payload = ContactCreate(
        name=buyer.contact,
        job_title=buyer.job_title,
        email=f"{_mailbox(buyer.contact)}@{EMAIL_DOMAIN}",
        is_primary=True,
    )
    service = ContactService(_desk(seeding, buyer.owner))
    return await service.create(seeding.ids[buyer.name_en], payload)


async def _opportunity(seeding: Seeding, deal: Deal) -> Opportunity:
    service = OpportunityService(_desk(seeding, deal.owner))
    steps = await _stages(seeding, StageOutcome.OPEN)
    contact = next(each.contact for each in CUSTOMERS if each.name_en == deal.customer)
    opportunity = await service.create(
        OpportunityCreate(
            title=deal.title,
            customer_id=seeding.ids[deal.customer],
            contact_id=seeding.ids[contact],
            stage_id=steps[min(deal.step, len(steps)) - 1],
            estimated_value=Decimal(deal.value),
            currency_code=deal.currency,
            expected_close_on=_today() + timedelta(days=deal.closes_in_days),
        )
    )
    if deal.won is None:
        return opportunity
    outcome = StageOutcome.WON if deal.won else StageOutcome.LOST
    move = OpportunityMove(
        version=opportunity.version,
        stage_id=(await _stages(seeding, outcome))[0],
        lost_reason_id=None if deal.won else await _any_reason(seeding),
    )
    return await service.move(opportunity.id, move)


async def _lead(seeding: Seeding, enquiry: Enquiry) -> Lead:
    service = LeadService(_desk(seeding, enquiry.owner))
    lead = await service.create(
        LeadCreate(
            subject=enquiry.subject,
            company_name=enquiry.company,
            contact_name=enquiry.contact,
            email=f"{_mailbox(enquiry.contact)}@{EMAIL_DOMAIN}",
        )
    )
    return await service.act(lead.id, "contact", lead.version) if enquiry.contacted else lead


async def _activity(seeding: Seeding, plan: Plan) -> CrmActivity:
    about = "opportunity_id" if plan.about in {deal.title for deal in DEALS} else "lead_id"
    payload = ActivityCreate.model_validate(
        {
            "kind": plan.kind,
            "subject": plan.subject,
            "scheduled_at": datetime.combine(_today() + timedelta(days=plan.in_days), MORNING),
            "done": plan.result is not None,
            "result": plan.result,
            about: seeding.ids[plan.about],
        }
    )
    return await ActivityService(_desk(seeding, plan.owner)).create(payload)


async def _stages(seeding: Seeding, outcome: StageOutcome) -> list[uuid.UUID]:
    statement = select(PipelineStage.id).where(
        PipelineStage.organization_id == seeding.organization_id,
        PipelineStage.outcome == outcome,
        PipelineStage.active,
    )
    found: Any = await seeding.session.execute(statement.order_by(PipelineStage.position))
    return list(found.scalars())


async def _any_reason(seeding: Seeding) -> uuid.UUID | None:
    statement = select(LostReason.id).where(
        LostReason.organization_id == seeding.organization_id, LostReason.active
    )
    ordered = statement.order_by(LostReason.name_en).limit(1)
    return (await seeding.session.execute(ordered)).scalar_one_or_none()


def _mailbox(name: str) -> str:
    return name.lower().replace(" ", ".")


def _today() -> date:
    return datetime.now(UTC).date()
