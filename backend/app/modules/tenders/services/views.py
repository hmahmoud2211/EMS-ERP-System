"""Builds the read models of tenders, with a fixed number of queries per page (D-129)."""

import uuid
from collections.abc import Collection, Sequence

from app.modules.crm.interface import parties
from app.modules.documents.interface import has_documents
from app.modules.sales import interface as sales
from app.modules.tenders import permissions
from app.modules.tenders.enums import TenderKind, TenderStatus
from app.modules.tenders.models import TENDER, Tender, TenderDeadline
from app.modules.tenders.schemas.deadlines import DeadlineRead, TenderBrief, UpcomingDeadline
from app.modules.tenders.schemas.tenders import TenderListItem, TenderRead
from app.modules.tenders.services.access import TenderDesk
from app.modules.users.interface import user_summaries
from app.shared.schemas.money import money


class TenderViews:
    def __init__(self, desk: TenderDesk) -> None:
        self.desk = desk
        self.session = desk.session

    async def list_items(self, tenders: Collection[Tender]) -> list[TenderListItem]:
        named = await parties(
            self.session,
            self.desk.registry,
            self.desk.caller,
            customers=(each.customer_id for each in tenders),
            opportunities=(each.opportunity_id for each in tenders),
        )
        owners = await user_summaries(self.session, {each.owner_user_id for each in tenders})
        return [
            TenderListItem(
                id=tender.id,
                number=tender.number,
                kind=TenderKind(tender.kind),
                title=tender.title,
                status=TenderStatus(tender.status),
                customer=named.customers[tender.customer_id],
                opportunity=named.opportunities.get(tender.opportunity_id),
                owner=owners.get(tender.owner_user_id),
                reference=tender.reference,
                estimated_value=money(tender.estimated_value, tender.currency_code),
                submission_due_at=tender.submission_due_at,
                version=tender.version,
                created_at=tender.created_at,
                updated_at=tender.updated_at,
            )
            for tender in tenders
        ]

    async def read(self, tender: Tender) -> TenderRead:
        desk = self.desk
        [item] = await self.list_items([tender])
        deadlines = await desk.deadlines.all(
            TenderDeadline.tender_id == tender.id,
            order_by=(TenderDeadline.due_at, TenderDeadline.id),
        )
        offers = await sales.offers(self.session, desk.registry, desk.caller, [tender.quotation_id])
        authors = await user_summaries(
            self.session, {each for each in [tender.created_by_id] if each is not None}
        )
        deletable = tender.status == TenderStatus.OPEN and not await has_documents(
            self.session, desk.organization_id, TENDER, tender.id
        )
        return TenderRead(
            **item.model_dump(),
            description=tender.description,
            currency_code=tender.currency_code,
            needs_technical_offer=tender.needs_technical_offer,
            needs_commercial_offer=tender.needs_commercial_offer,
            quotation_id=tender.quotation_id,
            commercial_offer=offers.get(tender.quotation_id) if tender.quotation_id else None,
            technical_link_id=tender.technical_link_id,
            submitted_at=tender.submitted_at,
            submitted_revision_no=tender.submitted_revision_no,
            outcome_on=tender.outcome_on,
            outcome_note=tender.outcome_note,
            awarded_value=money(tender.awarded_value, tender.currency_code),
            deadlines=[DeadlineRead.model_validate(each) for each in deadlines],
            created_by=authors.get(tender.created_by_id) if tender.created_by_id else None,
            can_update=await desk.may(permissions.UPDATE, tender.id),
            can_delete=deletable and await desk.may(permissions.DELETE, tender.id),
            can_submit=await desk.may(permissions.SUBMIT, tender.id),
            can_manage_documents=await desk.may(permissions.DOCUMENTS_MANAGE, tender.id),
        )

    async def upcoming(self, deadlines: Sequence[TenderDeadline]) -> list[UpcomingDeadline]:
        """One query for their tenders."""
        wanted: set[uuid.UUID] = {each.tender_id for each in deadlines}
        tenders = {each.id: each for each in await self.desk.tenders.all(Tender.id.in_(wanted))}
        return [
            UpcomingDeadline(
                **DeadlineRead.model_validate(each).model_dump(),
                tender=TenderBrief.model_validate(tenders[each.tender_id]),
            )
            for each in deadlines
        ]
