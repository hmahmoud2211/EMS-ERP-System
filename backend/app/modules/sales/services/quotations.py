"""Quotations (D-126): opening one, changing it, a new revision, and deleting one entered by
mistake."""

import uuid
from typing import Any, Final

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.approvals.interface import current_approval
from app.modules.crm import interface as crm
from app.modules.sales import permissions
from app.modules.sales.enums import REVISABLE, REVISION, RevisionStatus
from app.modules.sales.exceptions import SalesError, sales_error
from app.modules.sales.models import QUOTATION, Quotation, QuotationRevision
from app.modules.sales.schemas.quotations import QuotationCreate, QuotationRevise, QuotationUpdate
from app.modules.sales.services.access import SalesDesk
from app.modules.sales.services.numbers import next_number
from app.modules.sales.services.owners import check_owner, tell_owner
from app.modules.sales.services.revisions import Revisions, follow
from app.shared.repositories.reference import get_currency
from app.shared.services.records import apply, merged

# A quotation's own fields: the rest are its current revision's.
_OWN: Final = frozenset({"owner_user_id", "opportunity_id"})


def invalid(field: str, code: FieldErrorCode = FieldErrorCode.INVALID_REFERENCE) -> AppError:
    return AppError(ErrorCode.VALIDATION_ERROR, details=[field_detail(field, code)])


class QuotationService:
    def __init__(self, desk: SalesDesk) -> None:
        self.desk = desk
        self.session = desk.session
        self.organization_id = desk.organization_id
        self.revisions = Revisions(desk.session, desk.organization_id)

    async def create(self, payload: QuotationCreate) -> Quotation:
        desk = self.desk
        await crm.check_customer(self.session, desk.registry, desk.caller, payload.customer_id)
        owner = payload.owner_user_id or desk.user_id
        await check_owner(desk, permissions.CREATE, owner)
        terms = payload.model_dump(exclude={"customer_id", "opportunity_id", "owner_user_id"})
        await self._check_terms(payload.customer_id, terms)
        await crm.check_opportunity(
            self.session, desk.registry, desk.caller, payload.customer_id, payload.opportunity_id
        )
        quotation = Quotation(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            number=await next_number(self.session, self.organization_id),
            customer_id=payload.customer_id,
            opportunity_id=payload.opportunity_id,
            owner_user_id=owner,
            revision_no=1,
            title=payload.title,
            status=RevisionStatus.DRAFT,
        )
        revision = QuotationRevision(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            quotation_id=quotation.id,
            revision_no=1,
            status=RevisionStatus.DRAFT,
            **terms,
        )
        self.session.add(quotation)
        await self.session.flush()
        self.session.add(revision)
        await self.session.flush()
        await self.revisions.recount(quotation, revision)
        await tell_owner(desk, quotation)
        return await self._committed(quotation)

    async def update(self, quotation_id: uuid.UUID, payload: QuotationUpdate) -> Quotation:
        desk = self.desk
        quotation = await desk.to_change(quotation_id, permissions.UPDATE, payload.version)
        changes = payload.changes()
        own = {name: value for name, value in changes.items() if name in _OWN}
        terms = {name: value for name, value in changes.items() if name not in _OWN}
        handed_over = own.get("owner_user_id", quotation.owner_user_id) != quotation.owner_user_id
        if handed_over:
            await check_owner(desk, permissions.UPDATE, own["owner_user_id"])
        if own.get("opportunity_id", quotation.opportunity_id) != quotation.opportunity_id:
            await crm.check_opportunity(
                self.session,
                desk.registry,
                desk.caller,
                quotation.customer_id,
                own["opportunity_id"],
            )
        revision = await self.revisions.current(quotation)
        if terms:
            revision = await self.revisions.editable(quotation)
            new = {name: value for name, value in terms.items() if value != getattr(revision, name)}
            await self._check_terms(quotation.customer_id, new, revision)
            apply(revision, new)
        apply(quotation, own)
        if terms:
            await self.revisions.recount(quotation, revision)
        else:
            follow(quotation, revision)
        if handed_over:
            await tell_owner(desk, quotation)
        return await self._committed(quotation)

    async def revise(self, quotation_id: uuid.UUID, payload: QuotationRevise) -> Quotation:
        quotation = await self.desk.to_change(quotation_id, permissions.UPDATE, payload.version)
        revision = await self.revisions.current(quotation)
        if revision.status not in REVISABLE:
            raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
        if REVISION.can("supersede", revision.status):
            revision.status = REVISION.target("supersede", revision.status)
        await self.revisions.following(quotation, revision)
        return await self._committed(quotation)

    async def delete(self, quotation_id: uuid.UUID) -> None:
        """One that never went for approval, with its revision and bill of quantities."""
        quotation = await self.desk.to_change(quotation_id, permissions.DELETE)
        approval = await current_approval(
            self.session, self.organization_id, QUOTATION, quotation.id
        )
        if approval is not None or quotation.revision_no > 1:
            raise sales_error(SalesError.QUOTATION_SUBMITTED)
        await self.session.delete(quotation)
        await self.session.commit()

    async def _check_terms(
        self,
        customer_id: uuid.UUID,
        terms: dict[str, Any],
        revision: QuotationRevision | None = None,
    ) -> None:
        """What changes of them: whom it is addressed to, its currency, and one discount."""
        desk = self.desk
        if "contact_id" in terms:
            await crm.check_contact(
                self.session, desk.registry, desk.caller, customer_id, terms["contact_id"]
            )
        if "currency_code" in terms:
            currency = await get_currency(self.session, terms["currency_code"])
            if currency is None:
                raise invalid("currency_code")
            if not currency.is_active:
                raise invalid("currency_code", FieldErrorCode.INACTIVE_REFERENCE)
        pair = ("discount_percent", "discount_amount")
        discounts = merged(revision, terms, *pair) if revision is not None else terms
        if all(discounts.get(name) is not None for name in pair):
            raise invalid("discount_amount", FieldErrorCode.OUT_OF_RANGE)

    async def _committed(self, quotation: Quotation) -> Quotation:
        await self.session.commit()
        await self.session.refresh(quotation)
        return quotation
