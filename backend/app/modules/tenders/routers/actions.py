"""What becomes of a tender: `/tenders/{id}/actions/*` (D-129, BUSINESS_WORKFLOWS A6). Each returns
the tender, at its new version.

    open -submit-> submitted -award-> awarded, or -lose-> lost
    open -decline-> declined (no bid)
    open or submitted -cancel-> cancelled (by the issuer)
"""

import uuid

from fastapi import APIRouter, Depends

from app.core.idempotency import require_idempotency_key
from app.modules.tenders.routers.common import (
    CONFLICT_RESPONSES,
    ITEM,
    TAGS,
    SubmitDesk,
    UpdateDesk,
)
from app.modules.tenders.schemas.tenders import (
    TenderAward,
    TenderDecline,
    TenderOutcome,
    TenderRead,
    TenderSubmit,
)
from app.modules.tenders.services.outcomes import TenderOutcomes
from app.modules.tenders.services.views import TenderViews

router = APIRouter(prefix=f"{ITEM}/actions", tags=TAGS)


@router.post("/submit", name="tenders_submit_tender", responses=CONFLICT_RESPONSES)
async def submit_tender(
    tender_id: uuid.UUID, payload: TenderSubmit, desk: SubmitDesk
) -> TenderRead:
    """Handed in by its deadline, with the offers it asks for: the technical document, and the
    quotation, whose current revision was approved."""
    tender = await TenderOutcomes(desk).submit(tender_id, payload)
    return await TenderViews(desk).read(tender)


@router.post(
    "/award",
    name="tenders_award_tender",
    dependencies=[Depends(require_idempotency_key)],
    responses=CONFLICT_RESPONSES,
)
async def award_tender(tender_id: uuid.UUID, payload: TenderAward, desk: SubmitDesk) -> TenderRead:
    """Won, for `awarded_value`. A contract may follow (P4-09)."""
    tender = await TenderOutcomes(desk).award(tender_id, payload)
    return await TenderViews(desk).read(tender)


@router.post("/lose", name="tenders_lose_tender", responses=CONFLICT_RESPONSES)
async def lose_tender(tender_id: uuid.UUID, payload: TenderOutcome, desk: SubmitDesk) -> TenderRead:
    tender = await TenderOutcomes(desk).lose(tender_id, payload)
    return await TenderViews(desk).read(tender)


@router.post("/decline", name="tenders_decline_tender", responses=CONFLICT_RESPONSES)
async def decline_tender(
    tender_id: uuid.UUID, payload: TenderDecline, desk: UpdateDesk
) -> TenderRead:
    """Not bidding, and why."""
    tender = await TenderOutcomes(desk).decline(tender_id, payload)
    return await TenderViews(desk).read(tender)


@router.post("/cancel", name="tenders_cancel_tender", responses=CONFLICT_RESPONSES)
async def cancel_tender(
    tender_id: uuid.UUID, payload: TenderOutcome, desk: UpdateDesk
) -> TenderRead:
    """The issuer called it off."""
    tender = await TenderOutcomes(desk).cancel(tender_id, payload)
    return await TenderViews(desk).read(tender)
