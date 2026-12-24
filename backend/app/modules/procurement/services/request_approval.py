"""Sending a purchase request for approval, and what its outcome does (D-089, D-167,
BUSINESS_WORKFLOWS B2 and B3).

The organization sets up a request type for purchase requests, with its workflow. Its thresholds are
conditions of the workflow's steps: the expected total (`amount`, with its currency), what the
budget said, and what the request is for. A request whose total isn't known passes every step that
an amount decides, since missing data never skips an approval. Neither whoever sends it nor whoever
asked for it approves it.
"""

import uuid
from datetime import UTC, datetime
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, ErrorCode
from app.modules.approvals import interface as approvals
from app.modules.inventory.interface import check_items
from app.modules.procurement.enums import REQUEST as MACHINE
from app.modules.procurement.enums import BudgetCheck, PurchaseRequestStatus, RequestOrigin
from app.modules.procurement.exceptions import ProcurementError, procurement_error
from app.modules.procurement.models import PURCHASE_REQUEST, PurchaseRequest
from app.modules.procurement.schemas.requests import (
    PurchaseRequestSubmit,
    PurchaseRequestWithdraw,
)
from app.modules.procurement.services.request_checks import wanted_items
from app.modules.procurement.services.request_desk import RequestDesk
from app.shared.repositories.records import RecordRepository
from app.shared.services.approvables import (
    ApprovableType,
    ApprovalOutcome,
    ApprovalSubject,
    Fact,
    FactKind,
    Outcome,
)
from app.shared.services.record_sources import BudgetQuestion

ACTIONS: Final = {
    Outcome.APPROVED: "approve",
    Outcome.REJECTED: "reject",
    Outcome.RETURNED: "return",
    Outcome.CANCELLED: "withdraw",
}


class RequestApprovals:
    def __init__(self, desk: RequestDesk) -> None:
        self.desk = desk
        self.session = desk.session

    async def submit(
        self, request_id: uuid.UUID, payload: PurchaseRequestSubmit
    ) -> PurchaseRequest:
        """A draft starts an approval. A returned one goes back into its own, under the same
        workflow version and for the same requester."""
        desk = self.desk
        request = await desk.to_change(request_id, payload.version)
        returned = request.status == PurchaseRequestStatus.RETURNED
        status = MACHINE.target("submit", request.status)
        # What it asks for can still be had: a product may have gone out of use since.
        lines = await desk.lines_of(request_id)
        await check_items(self.session, desk.organization_id, wanted_items(lines))
        workflow_id = None
        if returned:
            state = await self._state(request)
            requester, request_type_id = state.requester_user_id, state.request_type_id
        else:
            chosen = await approvals.chosen_type(
                self.session, desk.registry, desk.caller, PURCHASE_REQUEST, payload.request_type_id
            )
            if chosen is None:
                raise procurement_error(ProcurementError.APPROVAL_UNAVAILABLE)
            requester, request_type_id = desk.user_id, chosen.id
            workflow_id = chosen.workflow_definition_id
        request.budget_check = await self._check_budget(request)
        request.status, request.submitted_at = status, datetime.now(UTC)
        subject = request_subject(request, requester, request_type_id)
        await self.session.flush()  # Before the engine, whose outcome may already move it on.
        if workflow_id is None:
            await approvals.resubmit(self.session, desk.registry, subject, desk.user_id)
        else:
            await approvals.submit(self.session, desk.registry, subject, workflow_id)
        return await desk.committed(request)

    async def withdraw(
        self, request_id: uuid.UUID, payload: PurchaseRequestWithdraw
    ) -> PurchaseRequest:
        """Once returned, or in review where its workflow allows it: a draft again."""
        desk = self.desk
        request = await desk.to_change(request_id, payload.version)
        MACHINE.target("withdraw", request.status)
        state = await self._state(request)
        subject = request_subject(request, state.requester_user_id, state.request_type_id)
        await approvals.cancel(self.session, desk.registry, subject, desk.user_id, payload.comment)
        return await desk.committed(request)

    async def _check_budget(self, request: PurchaseRequest) -> BudgetCheck:
        """Asks the budget provider of the record it is for (B2)."""
        if request.source_type is None or request.source_id is None:
            return BudgetCheck.NOT_CHECKED
        configuration = await self.desk.configuration()
        source = self.desk.registry.purchase_sources.find(request.source_type, configuration)
        if source is None or source.budget is None or request.estimated_total is None:
            return BudgetCheck.NOT_CHECKED
        question = BudgetQuestion(
            organization_id=request.organization_id,
            source_id=request.source_id,
            request_id=request.id,
            amount=request.estimated_total,
            currency_code=request.currency_code,
        )
        standing = await source.budget(self.session, question)
        return BudgetCheck.NOT_CHECKED if standing is None else BudgetCheck(standing)

    async def _state(self, request: PurchaseRequest) -> approvals.ApprovalState:
        state = await approvals.current_approval(
            self.session, request.organization_id, PURCHASE_REQUEST, request.id
        )
        if state is None:
            raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
        return state


def origin_of(request: PurchaseRequest) -> RequestOrigin:
    if request.department_id is not None:
        return RequestOrigin.DEPARTMENT
    return RequestOrigin.WAREHOUSE if request.warehouse_id is not None else RequestOrigin.SOURCE


def request_subject(
    request: PurchaseRequest, requester: uuid.UUID, request_type_id: uuid.UUID | None
) -> ApprovalSubject:
    """The request as approvers see it, and as the workflow routes it."""
    asked_by = request.requested_by_id
    return ApprovalSubject(
        entity_type=PURCHASE_REQUEST,
        entity_id=request.id,
        organization_id=request.organization_id,
        requester_user_id=requester,
        reference=request.number,
        prepared_by_user_id=asked_by if asked_by != requester else None,
        amount=request.estimated_total,
        currency_code=request.currency_code if request.estimated_total is not None else None,
        facts={
            "origin": origin_of(request).value,
            "budget": request.budget_check or BudgetCheck.NOT_CHECKED.value,
            "department_id": request.department_id,
            "warehouse_id": request.warehouse_id,
        },
        request_type_id=request_type_id,
    )


async def apply_outcome(session: AsyncSession, outcome: ApprovalOutcome) -> None:
    """Moves the request to its approval's outcome. `submit` moved it into review."""
    action = ACTIONS.get(outcome.outcome)
    if action is None:
        return
    requests = RecordRepository(session, PurchaseRequest, outcome.organization_id)
    request = await requests.get(outcome.entity_id, lock=True)
    if request is None:
        msg = "An approval outlived its purchase request"
        raise LookupError(msg)
    request.status = MACHINE.target(action, request.status)
    if outcome.outcome is Outcome.APPROVED:
        request.approved_at = datetime.now(UTC)
    elif outcome.outcome is Outcome.CANCELLED:
        request.submitted_at = request.budget_check = None


APPROVABLE_REQUEST: Final = ApprovableType(
    PURCHASE_REQUEST,
    hook=apply_outcome,
    facts=(
        Fact("origin", FactKind.CHOICE, tuple(RequestOrigin)),
        Fact("budget", FactKind.CHOICE, tuple(BudgetCheck)),
        Fact("department_id", FactKind.UUID),
        Fact("warehouse_id", FactKind.UUID),
    ),
    link="/procurement/requests/{id}",
)
