"""Builds the read models of quotations, with a fixed number of queries per page (D-126).

Costs and margins are left out, not sent as null, where `sales.quotations.cost_view` doesn't cover
the quotation's owner: the routes that return them leave unset fields out.
"""

import uuid
from collections import defaultdict
from collections.abc import Collection, Sequence
from decimal import Decimal
from typing import Any

from app.modules.approvals.interface import RecordApproval, current_approval
from app.modules.crm.interface import parties
from app.modules.inventory.interface import ProductSummary, product_summaries
from app.modules.sales import permissions
from app.modules.sales.enums import RevisionStatus
from app.modules.sales.models import QUOTATION, Quotation, QuotationLine, QuotationRevision
from app.modules.sales.schemas.boq import COST_FIELDS, LineRead, SectionRead
from app.modules.sales.schemas.quotations import (
    REVISION_COST_FIELDS,
    QuotationListItem,
    QuotationRead,
    RevisionList,
    RevisionRead,
    RevisionSummary,
)
from app.modules.sales.services.access import SalesDesk
from app.modules.sales.services.revisions import Revisions, stored
from app.modules.users.interface import UserSummary, user_summaries
from app.shared.schemas.money import Money
from app.shared.services.masking import without
from app.shared.services.records import found

ZERO = Decimal(0)
_LINE_FIELDS = LineRead.model_fields.keys() - {"product"}


class QuotationViews:
    def __init__(self, desk: SalesDesk) -> None:
        self.desk = desk
        self.session = desk.session
        self.revisions = Revisions(desk.session, desk.organization_id)

    async def list_items(self, quotations: Collection[Quotation]) -> list[QuotationListItem]:
        currents = await self.revisions.currents(quotations)
        named = await parties(
            self.session,
            self.desk.registry,
            self.desk.caller,
            customers=(each.customer_id for each in quotations),
            opportunities=(each.opportunity_id for each in quotations),
        )
        owners = await user_summaries(self.session, {each.owner_user_id for each in quotations})
        items = []
        for quotation in quotations:
            current = currents[quotation.id]
            items.append(
                QuotationListItem(
                    id=quotation.id,
                    number=quotation.number,
                    title=quotation.title,
                    status=RevisionStatus(quotation.status),
                    revision_no=quotation.revision_no,
                    customer=named.customers[quotation.customer_id],
                    opportunity=named.opportunities.get(quotation.opportunity_id),
                    owner=owners.get(quotation.owner_user_id),
                    total=Money(amount=current.total, currency=current.currency_code),
                    valid_until=current.valid_until,
                    version=quotation.version,
                    created_at=quotation.created_at,
                    updated_at=quotation.updated_at,
                )
            )
        return items

    async def read(self, quotation: Quotation) -> QuotationRead:
        [item] = await self.list_items([quotation])
        current = await self.revisions.current(quotation)
        costs = await self.desk.may(permissions.COST_VIEW, quotation.id)
        state = await current_approval(
            self.session, self.desk.organization_id, QUOTATION, quotation.id
        )
        # An earlier revision's approval is no longer this one's.
        shown = state is not None and current.submitted_at is not None
        deletable = state is None and quotation.revision_no == 1
        return QuotationRead(
            **item.model_dump(),
            revision=await self.revision(current, costs=costs),
            approval=RecordApproval.model_validate(state) if shown else None,
            can_update=await self.desk.may(permissions.UPDATE, quotation.id),
            can_delete=deletable and await self.desk.may(permissions.DELETE, quotation.id),
            can_see_costs=costs,
        )

    async def history(self, quotation: Quotation) -> RevisionList:
        revisions = await self.revisions.revisions.all(
            QuotationRevision.quotation_id == quotation.id,
            order_by=(QuotationRevision.revision_no.desc(),),
        )
        authors = await self._authors(revisions)
        return RevisionList(
            items=[RevisionSummary(**_summary(each, authors)) for each in revisions]
        )

    async def numbered(self, quotation: Quotation, revision_no: int) -> RevisionRead:
        revision = found(await self.revisions.numbered(quotation, revision_no))
        costs = await self.desk.may(permissions.COST_VIEW, quotation.id)
        return await self.revision(revision, costs=costs)

    async def revision(self, revision: QuotationRevision, *, costs: bool) -> RevisionRead:
        sections, lines = await self.revisions.bill(revision.id)
        by_section: dict[uuid.UUID, list[LineRead]] = defaultdict(list)
        products = await product_summaries(
            self.session,
            self.desk.organization_id,
            {line.product_id for line in lines if line.product_id is not None},
        )
        for line in lines:
            product = None if line.product_id is None else products[line.product_id]
            by_section[line.section_id].append(_line(line, product, costs=costs))
        named = await parties(
            self.session, self.desk.registry, self.desk.caller, (), contacts=[revision.contact_id]
        )
        figures = stored(revision, sum(1 for line in lines if line.unit_cost is None))
        read = RevisionRead(
            **_summary(revision, await self._authors([revision])),
            contact=named.contacts.get(revision.contact_id),
            discount_percent=revision.discount_percent,
            discount_amount=revision.discount_amount,
            tax_percent=revision.tax_percent,
            payment_terms=revision.payment_terms,
            delivery_terms=revision.delivery_terms,
            notes=revision.notes,
            answer_note=revision.answer_note,
            sections=[
                SectionRead(
                    id=section.id,
                    position=section.position,
                    title=section.title,
                    subtotal=sum((each.amount for each in by_section[section.id]), ZERO),
                    lines=by_section[section.id],
                    version=section.version,
                )
                for section in sections
            ],
            cost_total=figures.cost_total,
            margin=figures.margin,
            margin_percent=figures.margin_percent,
            uncosted_lines=figures.uncosted,
        )
        return read if costs else without(read, REVISION_COST_FIELDS)

    async def _authors(
        self, revisions: Sequence[QuotationRevision]
    ) -> dict[uuid.UUID, UserSummary]:
        wanted = {each.created_by_id for each in revisions if each.created_by_id is not None}
        return await user_summaries(self.session, wanted)


def _line(line: QuotationLine, product: ProductSummary | None, *, costs: bool) -> LineRead:
    values = {name: getattr(line, name) for name in _LINE_FIELDS}
    read = LineRead(product=product, **values)
    return read if costs else without(read, COST_FIELDS)


def _summary(revision: QuotationRevision, authors: dict[uuid.UUID, UserSummary]) -> dict[str, Any]:
    return {
        "revision_no": revision.revision_no,
        "status": revision.status,
        "title": revision.title,
        "currency_code": revision.currency_code,
        "subtotal": revision.subtotal,
        "discount_total": revision.discount_total,
        "tax_total": revision.tax_total,
        "total": revision.total,
        "valid_until": revision.valid_until,
        "submitted_at": revision.submitted_at,
        "approved_at": revision.approved_at,
        "sent_on": revision.sent_on,
        "answered_on": revision.answered_on,
        "created_by": authors.get(revision.created_by_id) if revision.created_by_id else None,
        "created_at": revision.created_at,
    }
