"""What happens to a quotation's current revision: `/quotations/{id}/actions/*` (D-126,
BUSINESS_WORKFLOWS A2 to A5). Each returns the quotation, at its new version.

    draft -submit-> in_review -(its workflow)-> approved, rejected, or returned
    approved -send-> sent -accept-> accepted, or -decline-> declined
    sent -(valid_until passes)-> expired, which is still answered for an answer given in time
    approved, rejected, sent, declined, or expired -revise-> a new draft revision
"""

import uuid

from fastapi import APIRouter, Depends

from app.core.idempotency import require_idempotency_key
from app.modules.sales.routers.common import CONFLICT_RESPONSES, ITEM, TAGS, UpdateDesk
from app.modules.sales.schemas.quotations import (
    QuotationAnswer,
    QuotationRead,
    QuotationRevise,
    QuotationSend,
    QuotationSubmit,
    QuotationWithdraw,
)
from app.modules.sales.services.answers import QuotationAnswers
from app.modules.sales.services.approval import QuotationApprovals
from app.modules.sales.services.quotations import QuotationService
from app.modules.sales.services.views import QuotationViews

router = APIRouter(prefix=f"{ITEM}/actions", tags=TAGS)


@router.post(
    "/submit",
    name="sales_submit_quotation",
    response_model_exclude_unset=True,
    responses=CONFLICT_RESPONSES,
)
async def submit_quotation(
    quotation_id: uuid.UUID, payload: QuotationSubmit, desk: UpdateDesk
) -> QuotationRead:
    """For approval, through the organization's workflow for quotations: a draft, or a revision
    returned for changes. It needs lines with their costs, and a validity that hasn't passed.
    Neither whoever sends it nor its owner approves it (SoD-07)."""
    quotation = await QuotationApprovals(desk).submit(quotation_id, payload)
    return await QuotationViews(desk).read(quotation)


@router.post(
    "/withdraw",
    name="sales_withdraw_quotation",
    response_model_exclude_unset=True,
    responses=CONFLICT_RESPONSES,
)
async def withdraw_quotation(
    quotation_id: uuid.UUID, payload: QuotationWithdraw, desk: UpdateDesk
) -> QuotationRead:
    """Out of its approval: a draft again."""
    quotation = await QuotationApprovals(desk).withdraw(quotation_id, payload)
    return await QuotationViews(desk).read(quotation)


@router.post(
    "/send",
    name="sales_send_quotation",
    response_model_exclude_unset=True,
    responses=CONFLICT_RESPONSES,
)
async def send_quotation(
    quotation_id: uuid.UUID, payload: QuotationSend, desk: UpdateDesk
) -> QuotationRead:
    """An approved revision, given to the customer within its validity."""
    quotation = await QuotationAnswers(desk).send(quotation_id, payload)
    return await QuotationViews(desk).read(quotation)


@router.post(
    "/accept",
    name="sales_accept_quotation",
    dependencies=[Depends(require_idempotency_key)],
    response_model_exclude_unset=True,
    responses=CONFLICT_RESPONSES,
)
async def accept_quotation(
    quotation_id: uuid.UUID, payload: QuotationAnswer, desk: UpdateDesk
) -> QuotationRead:
    """The customer accepted it on `answered_on`, within its validity: also once it has expired,
    for an answer given in time."""
    quotation = await QuotationAnswers(desk).accept(quotation_id, payload)
    return await QuotationViews(desk).read(quotation)


@router.post(
    "/decline",
    name="sales_decline_quotation",
    response_model_exclude_unset=True,
    responses=CONFLICT_RESPONSES,
)
async def decline_quotation(
    quotation_id: uuid.UUID, payload: QuotationAnswer, desk: UpdateDesk
) -> QuotationRead:
    quotation = await QuotationAnswers(desk).decline(quotation_id, payload)
    return await QuotationViews(desk).read(quotation)


@router.post(
    "/revise",
    name="sales_revise_quotation",
    response_model_exclude_unset=True,
    responses=CONFLICT_RESPONSES,
)
async def revise_quotation(
    quotation_id: uuid.UUID, payload: QuotationRevise, desk: UpdateDesk
) -> QuotationRead:
    """A new draft revision, copied from the current one, which stays as it was. A revision that
    was approved or sent is superseded."""
    quotation = await QuotationService(desk).revise(quotation_id, payload)
    return await QuotationViews(desk).read(quotation)
