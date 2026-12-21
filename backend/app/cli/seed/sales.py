"""The synthetic quotations (sales_data): each is made, sent, and answered as its owner, through the
module's rules, and approved by whom its workflow names, the owner's direct manager (SoD-07)."""

import uuid
from datetime import timedelta
from decimal import Decimal
from functools import partial

from sqlalchemy import select

from app.cli.runtime import Operator
from app.cli.seed.crm_data import DEALS
from app.cli.seed.data import EMAIL_DOMAIN
from app.cli.seed.sales_data import OFFERS, Offer, Part, Stage
from app.cli.seed.seeding import Seeding
from app.modules.approvals.enums import ActionType, TaskStatus
from app.modules.approvals.models import WorkflowInstance, WorkflowTask
from app.modules.approvals.permissions import TASKS_ACT
from app.modules.approvals.services.tasks import TaskService
from app.modules.sales import permissions
from app.modules.sales.enums import LineKind
from app.modules.sales.models import QUOTATION, Quotation, QuotationRevision, QuotationSection
from app.modules.sales.schemas.boq import LineCreate, SectionCreate
from app.modules.sales.schemas.quotations import (
    QuotationAnswer,
    QuotationCreate,
    QuotationSend,
    QuotationSubmit,
)
from app.modules.sales.services.access import SalesDesk
from app.modules.sales.services.answers import QuotationAnswers
from app.modules.sales.services.approval import QuotationApprovals, today
from app.modules.sales.services.boq import BoqService
from app.modules.sales.services.quotations import QuotationService

VALID_FOR = timedelta(days=30)


async def seed_sales(seeding: Seeding) -> None:
    for offer in OFFERS:
        create = partial(_quotation, seeding, offer)
        await seeding.ensure("quotations", offer.title, Quotation, create, by="title")


def _desk(seeding: Seeding, owner: str) -> SalesDesk:
    """The owner's, with the authority of the seed."""
    caller = Operator(seeding.ids[f"{owner}@{EMAIL_DOMAIN}"])
    access = caller.access(seeding.organization_id, permissions.CREATE)
    return SalesDesk(seeding.session, seeding.runtime.registry, access)


async def _quotation(seeding: Seeding, offer: Offer) -> Quotation:
    desk = _desk(seeding, offer.owner)
    deal = next(each for each in DEALS if each.title == offer.deal)
    quotation = await QuotationService(desk).create(
        QuotationCreate(
            customer_id=seeding.ids[deal.customer],
            opportunity_id=seeding.ids[deal.title],
            title=offer.title,
            currency_code=offer.currency,
            valid_until=today() + VALID_FOR,
            payment_terms=offer.payment_terms,
            delivery_terms=offer.delivery_terms,
        )
    )
    boq = BoqService(desk)
    for position, part in enumerate(offer.parts, start=1):
        quotation = await _bill(boq, quotation.id, part, position)
    if offer.stage is Stage.DRAFT:
        return quotation
    submit = QuotationSubmit(version=quotation.version)
    quotation = await QuotationApprovals(desk).submit(quotation.id, submit)
    if offer.stage is Stage.IN_REVIEW:
        return quotation
    await approve(seeding, QUOTATION, quotation.id)
    answers = QuotationAnswers(desk)
    send = QuotationSend(version=await _version(desk, quotation.id))
    quotation = await answers.send(quotation.id, send)
    accept = QuotationAnswer(version=quotation.version, note="Synthetic acceptance")
    return await answers.accept(quotation.id, accept)


async def _bill(boq: BoqService, quotation_id: uuid.UUID, part: Part, position: int) -> Quotation:
    section = SectionCreate(title=part.title, position=position)
    quotation = await boq.add_section(quotation_id, section)
    section_id = await _section_at(boq.desk, quotation, position)
    for item in part.items:
        line = LineCreate(
            section_id=section_id,
            kind=LineKind(item.kind),
            description=item.description,
            unit=item.unit,
            quantity=Decimal(item.quantity),
            unit_price=Decimal(item.unit_price),
            unit_cost=Decimal(item.unit_cost),
        )
        quotation = await boq.add_line(quotation_id, line)
    return quotation


async def _section_at(desk: SalesDesk, quotation: Quotation, position: int) -> uuid.UUID:
    """The current revision's section at this position."""
    statement = (
        select(QuotationSection.id)
        .join(QuotationRevision, QuotationRevision.id == QuotationSection.revision_id)
        .where(
            QuotationRevision.organization_id == desk.organization_id,
            QuotationRevision.quotation_id == quotation.id,
            QuotationRevision.revision_no == quotation.revision_no,
            QuotationSection.position == position,
        )
    )
    section_id: uuid.UUID = (await desk.session.execute(statement)).scalar_one()
    return section_id


async def approve(seeding: Seeding, entity_type: str, entity_id: uuid.UUID) -> None:
    """Its pending task, approved by whom it was given to. Contracts are approved alike."""
    statement = (
        select(WorkflowTask.id, WorkflowTask.assignee_user_id)
        .join(WorkflowInstance, WorkflowInstance.id == WorkflowTask.workflow_instance_id)
        .where(
            WorkflowInstance.organization_id == seeding.organization_id,
            WorkflowInstance.entity_type == entity_type,
            WorkflowInstance.entity_id == entity_id,
            WorkflowTask.status == TaskStatus.PENDING,
            WorkflowTask.assignee_user_id.is_not(None),
        )
    )
    task_id, approver = (await seeding.session.execute(statement)).one()
    if approver is None:  # Ruled out above; the column may be empty for a pool's task.
        return
    access = Operator(approver).access(seeding.organization_id, TASKS_ACT)
    tasks = TaskService(seeding.session, access, seeding.runtime.registry)
    await tasks.act(task_id, ActionType.APPROVE, "Synthetic approval")


async def _version(desk: SalesDesk, quotation_id: uuid.UUID) -> int:
    """After its approval, which moved it on."""
    quotation = await desk.to_read(quotation_id)
    await desk.session.refresh(quotation)
    return quotation.version
