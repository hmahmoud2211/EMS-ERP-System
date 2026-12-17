"""Builds the read models of leads, opportunities, and the pipeline, with a fixed number of queries
per page."""

from collections.abc import Callable, Collection, Sequence
from decimal import Decimal

from app.modules.crm import permissions
from app.modules.crm.enums import LeadStatus, StageOutcome
from app.modules.crm.models import (
    Customer,
    CustomerContact,
    Lead,
    LeadSource,
    LostReason,
    Opportunity,
    OpportunityStageChange,
    PipelineStage,
)
from app.modules.crm.repositories.pipeline import SumInStage
from app.modules.crm.schemas.catalogs import CrmEntrySummary, StageSummary
from app.modules.crm.schemas.contacts import ContactSummary
from app.modules.crm.schemas.customers import CustomerSummary
from app.modules.crm.schemas.leads import LeadListItem, LeadOpportunity, LeadRead, LeadSummary
from app.modules.crm.schemas.opportunities import (
    OpportunityListItem,
    OpportunityRead,
    OpportunitySummary,
    PipelineSummary,
    PipelineTotals,
    StageChangeRead,
    StageTotals,
)
from app.modules.crm.services.access import CrmDesk
from app.modules.crm.services.related import Related
from app.shared.repositories.records import RecordRepository
from app.shared.schemas.money import Money, money

CENT = Decimal("0.0001")


class LeadViews:
    def __init__(self, desk: CrmDesk) -> None:
        self.desk = desk
        self.related = Related(desk)

    async def list_items(self, leads: Collection[Lead]) -> list[LeadListItem]:
        sources = await self.related.of(LeadSource, CrmEntrySummary, (x.source_id for x in leads))
        owners = await self.related.users(each.owner_user_id for each in leads)
        return [
            LeadListItem(
                **LeadSummary.model_validate(lead).model_dump(),
                status=LeadStatus(lead.status),
                company_name=lead.company_name,
                contact_name=lead.contact_name,
                source=sources.get(lead.source_id),
                owner=owners.get(lead.owner_user_id),
                value=money(lead.estimated_value, lead.currency_code),
                version=lead.version,
                created_at=lead.created_at,
                updated_at=lead.updated_at,
            )
            for lead in leads
        ]

    async def read(self, lead: Lead) -> LeadRead:
        [item] = await self.list_items([lead])
        customers = await self.related.of(Customer, CustomerSummary, [lead.customer_id])
        opportunities = RecordRepository(self.desk.session, Opportunity, lead.organization_id)
        opportunity = await opportunities.one(Opportunity.lead_id == lead.id)
        return LeadRead(
            **item.model_dump(),
            job_title=lead.job_title,
            email=lead.email,
            phone=lead.phone,
            city=lead.city,
            notes=lead.notes,
            disqualified_reason=lead.disqualified_reason,
            customer=customers.get(lead.customer_id),
            opportunity=LeadOpportunity.model_validate(opportunity) if opportunity else None,
            can_update=await self.desk.leads.may(permissions.UPDATE, lead.id),
            can_qualify=await self.desk.leads.may(permissions.CREATE, lead.id),
            can_delete=await self.desk.leads.may(permissions.DELETE, lead.id),
        )


class OpportunityViews:
    def __init__(self, desk: CrmDesk) -> None:
        self.desk = desk
        self.related = Related(desk)

    async def list_items(self, rows: Collection[Opportunity]) -> list[OpportunityListItem]:
        customers = await self.related.of(Customer, CustomerSummary, (x.customer_id for x in rows))
        stages = await self.related.of(PipelineStage, StageSummary, (x.stage_id for x in rows))
        owners = await self.related.users(each.owner_user_id for each in rows)
        return [
            OpportunityListItem(
                **OpportunitySummary.model_validate(row).model_dump(),
                customer=customers[row.customer_id],
                stage=stages[row.stage_id],
                probability=row.probability,
                value=money(row.estimated_value, row.currency_code),
                expected_close_on=row.expected_close_on,
                owner=owners.get(row.owner_user_id),
                closed_at=row.closed_at,
                version=row.version,
                created_at=row.created_at,
                updated_at=row.updated_at,
            )
            for row in rows
        ]

    async def read(self, opportunity: Opportunity) -> OpportunityRead:
        [item] = await self.list_items([opportunity])
        of = self.related.of
        contacts = await of(CustomerContact, ContactSummary, [opportunity.contact_id])
        sources = await of(LeadSource, CrmEntrySummary, [opportunity.source_id])
        leads = await of(Lead, LeadSummary, [opportunity.lead_id])
        reasons = await of(LostReason, CrmEntrySummary, [opportunity.lost_reason_id])
        may = self.desk.opportunities.may
        return OpportunityRead(
            **item.model_dump(),
            contact=contacts.get(opportunity.contact_id),
            source=sources.get(opportunity.source_id),
            lead=leads.get(opportunity.lead_id),
            lost_reason=reasons.get(opportunity.lost_reason_id),
            description=opportunity.description,
            can_update=await may(permissions.UPDATE, opportunity.id),
            can_delete=await may(permissions.DELETE, opportunity.id),
        )

    async def steps(self, steps: Sequence[OpportunityStageChange]) -> list[StageChangeRead]:
        named = [each.from_stage_id for each in steps] + [each.to_stage_id for each in steps]
        stages = await self.related.of(PipelineStage, StageSummary, named)
        authors = await self.related.users(each.created_by_id for each in steps)
        return [
            StageChangeRead(
                id=step.id,
                from_stage=stages.get(step.from_stage_id),
                to_stage=stages[step.to_stage_id],
                note=step.note,
                created_by=authors.get(step.created_by_id),
                created_at=step.created_at,
            )
            for step in steps
        ]


def pipeline_summary(
    stages: Sequence[PipelineStage], sums: Sequence[SumInStage]
) -> PipelineSummary:
    """Every stage in use, and one that is not while there is something in it."""
    totals = []
    for stage in stages:
        mine = [each for each in sums if each.stage_id == stage.id]
        if not stage.active and not mine:
            continue
        named = StageSummary.model_validate(stage)
        totals.append(StageTotals(stage=named, **_totals(mine).model_dump()))
    ahead = {stage.id for stage in stages if stage.outcome == StageOutcome.OPEN}
    return PipelineSummary(
        stages=totals, open=_totals([each for each in sums if each.stage_id in ahead])
    )


def _totals(sums: Sequence[SumInStage]) -> PipelineTotals:
    """How many, and one sum for each currency."""
    currencies = sorted({each.currency for each in sums if each.currency is not None})

    def added(of: Callable[[SumInStage], Decimal | None]) -> list[Money]:
        amounts = {
            currency: sum(of(each) or Decimal(0) for each in sums if each.currency == currency)
            for currency in currencies
        }
        return [
            Money(amount=Decimal(amount).quantize(CENT), currency=currency)
            for currency, amount in amounts.items()
        ]

    return PipelineTotals(
        count=sum(each.count for each in sums),
        values=added(lambda each: each.value),
        weighted=added(lambda each: each.weighted),
    )
