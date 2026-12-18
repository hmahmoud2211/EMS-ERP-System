"""Sending a revision for approval, and what its outcome does (D-089, D-126, BUSINESS_WORKFLOWS A3
and A4).

The organization sets up a request type for quotations, with its workflow. A workflow may route by
the revision's value before tax (`amount`, with its currency), its margin, and its discount. Whoever
sends it can't approve it, nor can its owner (SoD-07). An approved revision changes no more.
"""

import uuid
from datetime import UTC, date, datetime
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.approvals import interface as approvals
from app.modules.sales import permissions
from app.modules.sales.enums import REVISION, RevisionStatus
from app.modules.sales.exceptions import SalesError, sales_error
from app.modules.sales.models import QUOTATION, Quotation, QuotationRevision
from app.modules.sales.schemas.quotations import QuotationSubmit, QuotationWithdraw
from app.modules.sales.services.access import SalesDesk
from app.modules.sales.services.revisions import Revisions, follow, stored
from app.modules.sales.services.totals import Totals
from app.shared.registries import ModuleRegistry
from app.shared.repositories.records import RecordRepository
from app.shared.services.approvables import (
    ApprovableType,
    ApprovalOutcome,
    ApprovalSubject,
    Fact,
    FactKind,
    Outcome,
)

_ACTIONS: Final = {
    Outcome.APPROVED: "approve",
    Outcome.REJECTED: "reject",
    Outcome.RETURNED: "return",
    Outcome.CANCELLED: "withdraw",
}


class QuotationApprovals:
    def __init__(self, desk: SalesDesk) -> None:
        self.desk = desk
        self.session = desk.session
        self.registry: ModuleRegistry = desk.registry
        self.organization_id = desk.organization_id
        self.revisions = Revisions(desk.session, desk.organization_id)

    async def submit(self, quotation_id: uuid.UUID, payload: QuotationSubmit) -> Quotation:
        """A draft starts an approval. A returned revision goes back into its own, under the same
        workflow version and for the same requester."""
        quotation = await self.desk.to_change(quotation_id, permissions.UPDATE, payload.version)
        revision = await self.revisions.current(quotation)
        returned = revision.status == RevisionStatus.RETURNED
        status = REVISION.target("submit", revision.status)
        figures = await self.revisions.recount(quotation, revision)
        await self._check_ready(revision, figures)
        workflow_id = None
        if returned:
            state = await self._state(quotation)
            requester, request_type_id = state.requester_user_id, state.request_type_id
        else:
            chosen = await approvals.chosen_type(
                self.session, self.registry, self.desk.caller, QUOTATION, payload.request_type_id
            )
            if chosen is None:
                raise sales_error(SalesError.APPROVAL_UNAVAILABLE)
            requester, request_type_id = self.desk.user_id, chosen.id
            workflow_id = chosen.workflow_definition_id
        subject = _subject(quotation, revision, figures, requester, request_type_id)
        revision.status = status
        revision.submitted_at = datetime.now(UTC)
        follow(quotation, revision)
        await self.session.flush()  # Before the engine, whose outcome may already move it on.
        if workflow_id is None:
            await approvals.resubmit(self.session, self.registry, subject, self.desk.user_id)
        else:
            await approvals.submit(self.session, self.registry, subject, workflow_id)
        return await self._committed(quotation)

    async def withdraw(self, quotation_id: uuid.UUID, payload: QuotationWithdraw) -> Quotation:
        """Once returned, or in review where its workflow allows it: a draft again."""
        quotation = await self.desk.to_change(quotation_id, permissions.UPDATE, payload.version)
        revision = await self.revisions.current(quotation)
        REVISION.target("withdraw", revision.status)
        state = await self._state(quotation)
        subject = _subject(
            quotation, revision, stored(revision), state.requester_user_id, state.request_type_id
        )
        await approvals.cancel(
            self.session, self.registry, subject, self.desk.user_id, payload.comment
        )
        return await self._committed(quotation)

    async def _check_ready(self, revision: QuotationRevision, figures: Totals) -> None:
        """Something offered, each line with its cost, and a validity that hasn't passed."""
        if figures.subtotal <= 0:
            raise sales_error(SalesError.NOTHING_OFFERED)
        if figures.uncosted:
            raise sales_error(SalesError.COSTS_MISSING)
        if revision.valid_until is None:
            detail = field_detail("valid_until", FieldErrorCode.REQUIRED)
            raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])
        if revision.valid_until < today():
            raise sales_error(SalesError.VALIDITY_PASSED)

    async def _state(self, quotation: Quotation) -> approvals.ApprovalState:
        state = await approvals.current_approval(
            self.session, self.organization_id, QUOTATION, quotation.id
        )
        if state is None:
            raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
        return state

    async def _committed(self, quotation: Quotation) -> Quotation:
        await self.session.commit()
        await self.session.refresh(quotation)
        return quotation


def today() -> date:
    return datetime.now(UTC).date()


def _subject(
    quotation: Quotation,
    revision: QuotationRevision,
    figures: Totals,
    requester: uuid.UUID,
    request_type_id: uuid.UUID | None,
) -> ApprovalSubject:
    """The revision as approvers see it, and as the workflow routes it."""
    others = [
        each
        for each in (quotation.owner_user_id, revision.created_by_id)
        if each is not None and each != requester
    ]
    return ApprovalSubject(
        entity_type=QUOTATION,
        entity_id=quotation.id,
        organization_id=quotation.organization_id,
        requester_user_id=requester,
        reference=f"{quotation.number} R{revision.revision_no}",
        prepared_by_user_id=others[0] if others else None,
        amount=figures.net,
        currency_code=revision.currency_code,
        facts={
            "margin_percent": figures.margin_percent,
            "discount_percent": figures.discount_share,
        },
        request_type_id=request_type_id,
    )


async def apply_outcome(session: AsyncSession, outcome: ApprovalOutcome) -> None:
    """Moves the current revision to its approval's outcome. `submit` moved it into review."""
    action = _ACTIONS.get(outcome.outcome)
    if action is None:
        return
    quotations = RecordRepository(session, Quotation, outcome.organization_id)
    quotation = await quotations.get(outcome.entity_id, lock=True)
    if quotation is None:
        msg = "An approval outlived its quotation"
        raise LookupError(msg)
    revision = await Revisions(session, outcome.organization_id).current(quotation)
    revision.status = REVISION.target(action, revision.status)
    if outcome.outcome is Outcome.APPROVED:
        revision.approved_at = datetime.now(UTC)
    follow(quotation, revision)


APPROVABLE_QUOTATION: Final = ApprovableType(
    QUOTATION,
    hook=apply_outcome,
    facts=(
        Fact("margin_percent", FactKind.DECIMAL),
        Fact("discount_percent", FactKind.DECIMAL),
    ),
    link="/sales/quotations/{id}",
)
