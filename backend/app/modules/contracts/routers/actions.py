"""What becomes of a contract: `/contracts/{id}/actions/*` (D-130, BUSINESS_WORKFLOWS A6, A7).
Each returns the contract, at its new version.

    draft -submit-> in_review -(its workflow)-> approved, rejected, or returned
    returned -submit-> in_review; in_review or returned -withdraw-> draft
    approved -sign-> active -complete-> completed, from which the warranty runs
    approved or active -terminate-> terminated
"""

import uuid

from fastapi import APIRouter

from app.modules.contracts.routers.common import (
    ITEM,
    OPTIONS,
    TAGS,
    UpdateDesk,
)
from app.modules.contracts.schemas.contracts import (
    ContractComplete,
    ContractSign,
    ContractSubmit,
    ContractTerminate,
    ContractWithdraw,
    CustomerContractRead,
)
from app.modules.contracts.services.approval import ContractApprovals
from app.modules.contracts.services.lifecycle import ContractLifecycle
from app.modules.contracts.services.views import ContractViews

router = APIRouter(prefix=f"{ITEM}/actions", tags=TAGS)


@router.post("/submit", name="contracts_submit_contract", **OPTIONS)
async def submit_contract(
    contract_id: uuid.UUID, payload: ContractSubmit, desk: UpdateDesk
) -> CustomerContractRead:
    """For approval, through the organization's workflow for contracts, with its dates and
    milestones that come to its value. Neither whoever sends it nor its owner approves it
    (SoD-07)."""
    contract = await ContractApprovals(desk).submit(contract_id, payload)
    return await ContractViews(desk).read(contract)


@router.post("/withdraw", name="contracts_withdraw_contract", **OPTIONS)
async def withdraw_contract(
    contract_id: uuid.UUID, payload: ContractWithdraw, desk: UpdateDesk
) -> CustomerContractRead:
    """Out of its approval: a draft again."""
    contract = await ContractApprovals(desk).withdraw(contract_id, payload)
    return await ContractViews(desk).read(contract)


@router.post("/sign", name="contracts_sign_contract", **OPTIONS)
async def sign_contract(
    contract_id: uuid.UUID, payload: ContractSign, desk: UpdateDesk
) -> CustomerContractRead:
    """Signed by both sides: active."""
    contract = await ContractLifecycle(desk).sign(contract_id, payload)
    return await ContractViews(desk).read(contract)


@router.post("/complete", name="contracts_complete_contract", **OPTIONS)
async def complete_contract(
    contract_id: uuid.UUID, payload: ContractComplete, desk: UpdateDesk
) -> CustomerContractRead:
    """Carried out. Its warranty ends `warranty_months` later."""
    contract = await ContractLifecycle(desk).complete(contract_id, payload)
    return await ContractViews(desk).read(contract)


@router.post("/terminate", name="contracts_terminate_contract", **OPTIONS)
async def terminate_contract(
    contract_id: uuid.UUID, payload: ContractTerminate, desk: UpdateDesk
) -> CustomerContractRead:
    """Ended early, and why."""
    contract = await ContractLifecycle(desk).terminate(contract_id, payload)
    return await ContractViews(desk).read(contract)
