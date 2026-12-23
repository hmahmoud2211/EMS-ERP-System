"""What becomes of a variation order: `/contracts/{id}/variations/{id}/actions/*` (D-130,
BUSINESS_WORKFLOWS G3 to G5). Each returns the variation, at its new version.

    draft -submit-> in_review -(its workflow)-> approved, rejected, or returned
    returned -submit-> in_review; in_review or returned -withdraw-> draft
    approved -accept-> accepted, which amends the contract, or -decline-> declined
"""

import uuid

from fastapi import APIRouter, Depends

from app.core.idempotency import require_idempotency_key
from app.modules.contracts.routers.common import OPTIONS, TAGS, AmendmentsDesk, VariationsDesk
from app.modules.contracts.routers.variations import VARIATION
from app.modules.contracts.schemas.variations import (
    VariationAnswer,
    VariationDetail,
    VariationSubmit,
    VariationWithdraw,
)
from app.modules.contracts.services.amendments import VariationAnswers
from app.modules.contracts.services.variation_approval import VariationApprovals
from app.modules.contracts.services.variation_views import variation_read

router = APIRouter(prefix=f"{VARIATION}/actions", tags=TAGS)


@router.post("/submit", name="contracts_submit_variation", **OPTIONS)
async def submit_variation(
    contract_id: uuid.UUID,
    variation_id: uuid.UUID,
    payload: VariationSubmit,
    desk: VariationsDesk,
) -> VariationDetail:
    """For internal approval, through the organization's workflow for variations, with its cost
    estimate (`409 contracts.estimate_missing`). Neither whoever sends it nor the contract's owner
    approves it (SoD-07)."""
    variation = await VariationApprovals(desk).submit(contract_id, variation_id, payload)
    return await variation_read(desk, await desk.to_read(contract_id), variation)


@router.post("/withdraw", name="contracts_withdraw_variation", **OPTIONS)
async def withdraw_variation(
    contract_id: uuid.UUID,
    variation_id: uuid.UUID,
    payload: VariationWithdraw,
    desk: VariationsDesk,
) -> VariationDetail:
    """Out of its approval: a draft again."""
    variation = await VariationApprovals(desk).withdraw(contract_id, variation_id, payload)
    return await variation_read(desk, await desk.to_read(contract_id), variation)


@router.post(
    "/accept",
    name="contracts_accept_variation",
    dependencies=[Depends(require_idempotency_key)],
    **OPTIONS,
)
async def accept_variation(
    contract_id: uuid.UUID,
    variation_id: uuid.UUID,
    payload: VariationAnswer,
    desk: AmendmentsDesk,
) -> VariationDetail:
    """The customer agreed: the contract is amended. Its value moves by the amount and its end by
    the days; more value adds a milestone, less reduces them from the last one back."""
    variation = await VariationAnswers(desk).accept(contract_id, variation_id, payload)
    return await variation_read(desk, await desk.to_read(contract_id), variation)


@router.post("/decline", name="contracts_decline_variation", **OPTIONS)
async def decline_variation(
    contract_id: uuid.UUID,
    variation_id: uuid.UUID,
    payload: VariationAnswer,
    desk: AmendmentsDesk,
) -> VariationDetail:
    variation = await VariationAnswers(desk).decline(contract_id, variation_id, payload)
    return await variation_read(desk, await desk.to_read(contract_id), variation)
