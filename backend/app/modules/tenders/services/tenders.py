"""Tenders (D-129): opening one, changing it while it is open, and deleting one entered by
mistake."""

import uuid
from typing import Any, Final

from app.core.exceptions import FieldErrorCode
from app.modules.crm import interface as crm
from app.modules.documents.interface import has_documents
from app.modules.tenders import permissions
from app.modules.tenders.enums import DeadlineKind, TenderStatus
from app.modules.tenders.exceptions import TenderError, tender_error
from app.modules.tenders.models import TENDER, Tender, TenderDeadline
from app.modules.tenders.schemas.tenders import TenderCreate, TenderUpdate
from app.modules.tenders.services.access import TenderDesk
from app.modules.tenders.services.checks import check_open, invalid
from app.modules.tenders.services.numbers import next_number
from app.modules.tenders.services.offers import Offers
from app.modules.tenders.services.owners import check_owner, tell_owner
from app.shared.services.currencies import check_currency
from app.shared.services.integrity import guarded_write
from app.shared.services.records import apply, found, merged

UNIQUE: Final = {"uq_tenders_quotation": "quotation_id"}
_FLAGS: Final = ("needs_technical_offer", "needs_commercial_offer")


class TenderService:
    def __init__(self, desk: TenderDesk) -> None:
        self.desk = desk
        self.session = desk.session
        self.organization_id = desk.organization_id
        self.offers = Offers(desk)

    async def create(self, payload: TenderCreate) -> Tender:
        desk = self.desk
        await crm.check_customer(self.session, desk.registry, desk.caller, payload.customer_id)
        owner = payload.owner_user_id or desk.user_id
        await check_owner(desk, permissions.CREATE, owner)
        await crm.check_opportunity(
            self.session, desk.registry, desk.caller, payload.customer_id, payload.opportunity_id
        )
        await check_currency(self.session, payload.currency_code)
        _check_flags(payload.model_dump(include=set(_FLAGS)))
        fields = payload.model_dump(exclude={"owner_user_id", "submission_remind_minutes_before"})
        tender = Tender(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            number=await next_number(self.session, self.organization_id),
            owner_user_id=owner,
            status=TenderStatus.OPEN,
            **fields,
        )
        self.session.add(tender)
        await self.session.flush()
        self.session.add(
            TenderDeadline(
                id=uuid.uuid7(),
                organization_id=self.organization_id,
                tender_id=tender.id,
                kind=DeadlineKind.SUBMISSION,
                due_at=payload.submission_due_at,
                remind_minutes_before=payload.submission_remind_minutes_before,
            )
        )
        await tell_owner(desk, tender)
        return await self._committed(tender)

    async def update(self, tender_id: uuid.UUID, payload: TenderUpdate) -> Tender:
        desk = self.desk
        tender = await desk.to_change(tender_id, permissions.UPDATE, payload.version)
        changes = payload.changes()
        owner = changes.pop("owner_user_id", tender.owner_user_id)
        new = {name: value for name, value in changes.items() if value != getattr(tender, name)}
        if new:
            check_open(tender)
        handed_over = owner != tender.owner_user_id
        if handed_over:
            await check_owner(desk, permissions.UPDATE, owner)
        await self._check(tender, new)
        async with guarded_write(self.session, UNIQUE):
            apply(tender, new)
            tender.owner_user_id = owner
        if "submission_due_at" in new:
            await self._move_submission(tender)
        if handed_over:
            await tell_owner(desk, tender)
        return await self._committed(tender)

    async def delete(self, tender_id: uuid.UUID) -> None:
        """An open one that keeps no documents, with its deadlines."""
        tender = await self.desk.to_change(tender_id, permissions.DELETE)
        if tender.status != TenderStatus.OPEN or await has_documents(
            self.session, self.organization_id, TENDER, tender.id
        ):
            raise tender_error(TenderError.TENDER_KEPT)
        await self.session.delete(tender)
        await self.session.commit()

    async def _check(self, tender: Tender, new: dict[str, Any]) -> None:
        desk = self.desk
        if "opportunity_id" in new:
            await crm.check_opportunity(
                self.session, desk.registry, desk.caller, tender.customer_id, new["opportunity_id"]
            )
        if "currency_code" in new:
            await check_currency(self.session, new["currency_code"])
        if "quotation_id" in new:
            await self.offers.check_quotation(tender, new["quotation_id"])
        if "technical_link_id" in new:
            await self.offers.check_link(tender, new["technical_link_id"])
        _check_flags(merged(tender, new, *_FLAGS))

    async def _move_submission(self, tender: Tender) -> None:
        deadline = found(
            await self.desk.deadlines.one(
                TenderDeadline.tender_id == tender.id,
                TenderDeadline.kind == DeadlineKind.SUBMISSION,
                lock=True,
            )
        )
        deadline.due_at = tender.submission_due_at

    async def _committed(self, tender: Tender) -> Tender:
        await self.session.commit()
        await self.session.refresh(tender)
        return tender


def _check_flags(flags: dict[str, Any]) -> None:
    """It asks for one offer at least."""
    if not any(flags.values()):
        raise invalid("needs_commercial_offer", FieldErrorCode.REQUIRED)
