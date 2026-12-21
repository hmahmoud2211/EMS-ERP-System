"""A contract's milestones and guarantees: `/contracts/{id}/milestones` and `…/guarantees` (D-130).
Each returns the contract, at its new version."""

import uuid

from fastapi import APIRouter, status

from app.modules.contracts.routers.common import (
    ITEM,
    OPTIONS,
    TAGS,
    UpdateDesk,
)
from app.modules.contracts.schemas.contracts import CustomerContractRead
from app.modules.contracts.schemas.guarantees import (
    GuaranteeCreate,
    GuaranteeRelease,
    GuaranteeUpdate,
)
from app.modules.contracts.schemas.milestones import MilestoneCreate, MilestoneUpdate
from app.modules.contracts.services.guarantees import Guarantees
from app.modules.contracts.services.milestones import Milestones
from app.modules.contracts.services.views import ContractViews

router = APIRouter(prefix=ITEM, tags=TAGS)
MILESTONE = "/milestones/{milestone_id}"
GUARANTEE = "/guarantees/{guarantee_id}"


@router.post(
    "/milestones",
    name="contracts_add_milestone",
    status_code=status.HTTP_201_CREATED,
    **OPTIONS,
)
async def add_milestone(
    contract_id: uuid.UUID, payload: MilestoneCreate, desk: UpdateDesk
) -> CustomerContractRead:
    """After the others, while its terms change (`409 contracts.contract_locked`)."""
    contract = await Milestones(desk).add(contract_id, payload)
    return await ContractViews(desk).read(contract)


@router.patch(MILESTONE, name="contracts_update_milestone", **OPTIONS)
async def update_milestone(
    contract_id: uuid.UUID, milestone_id: uuid.UUID, payload: MilestoneUpdate, desk: UpdateDesk
) -> CustomerContractRead:
    contract = await Milestones(desk).update(contract_id, milestone_id, payload)
    return await ContractViews(desk).read(contract)


@router.delete(MILESTONE, name="contracts_delete_milestone", **OPTIONS)
async def delete_milestone(
    contract_id: uuid.UUID, milestone_id: uuid.UUID, desk: UpdateDesk
) -> CustomerContractRead:
    """Those after it move up."""
    contract = await Milestones(desk).remove(contract_id, milestone_id)
    return await ContractViews(desk).read(contract)


@router.post(
    "/guarantees",
    name="contracts_add_guarantee",
    status_code=status.HTTP_201_CREATED,
    **OPTIONS,
)
async def add_guarantee(
    contract_id: uuid.UUID, payload: GuaranteeCreate, desk: UpdateDesk
) -> CustomerContractRead:
    """To a contract that is neither rejected nor terminated."""
    contract = await Guarantees(desk).add(contract_id, payload)
    return await ContractViews(desk).read(contract)


@router.patch(GUARANTEE, name="contracts_update_guarantee", **OPTIONS)
async def update_guarantee(
    contract_id: uuid.UUID, guarantee_id: uuid.UUID, payload: GuaranteeUpdate, desk: UpdateDesk
) -> CustomerContractRead:
    """While it is active (`409 contracts.guarantee_released`)."""
    contract = await Guarantees(desk).update(contract_id, guarantee_id, payload)
    return await ContractViews(desk).read(contract)


@router.post(f"{GUARANTEE}/actions/release", name="contracts_release_guarantee", **OPTIONS)
async def release_guarantee(
    contract_id: uuid.UUID, guarantee_id: uuid.UUID, payload: GuaranteeRelease, desk: UpdateDesk
) -> CustomerContractRead:
    """Given back by the customer."""
    contract = await Guarantees(desk).release(contract_id, guarantee_id, payload)
    return await ContractViews(desk).read(contract)


@router.delete(GUARANTEE, name="contracts_delete_guarantee", **OPTIONS)
async def delete_guarantee(
    contract_id: uuid.UUID, guarantee_id: uuid.UUID, desk: UpdateDesk
) -> CustomerContractRead:
    """One entered by mistake."""
    contract = await Guarantees(desk).remove(contract_id, guarantee_id)
    return await ContractViews(desk).read(contract)
