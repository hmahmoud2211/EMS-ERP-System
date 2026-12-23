"""Variation orders (D-130, BUSINESS_WORKFLOWS G): `/contracts/{id}/variations`, and
`/contract-variations/{id}`, the one its approvers open. What becomes of them is in
`variation_actions`."""

import uuid
from typing import Final

from fastapi import APIRouter, status

from app.modules.contracts.models import ContractVariation
from app.modules.contracts.routers.common import (
    CONFLICT_RESPONSES,
    ITEM,
    OPTIONS,
    TAGS,
    ReadDesk,
    VariationsDesk,
)
from app.modules.contracts.schemas.variations import (
    VariationCreate,
    VariationDetail,
    VariationRead,
    VariationUpdate,
)
from app.modules.contracts.services.variation_views import variation_read, variation_reads
from app.modules.contracts.services.variations import Variations

router = APIRouter(tags=TAGS)
LIST: Final = f"{ITEM}/variations"
VARIATION: Final = f"{LIST}/{{variation_id}}"


@router.get(LIST, name="contracts_list_variations", response_model_exclude_unset=True)
async def list_variations(contract_id: uuid.UUID, desk: ReadDesk) -> list[VariationRead]:
    """In the order they were raised."""
    contract = await desk.to_read(contract_id)
    variations = await desk.variations.all(
        ContractVariation.contract_id == contract.id, order_by=(ContractVariation.variation_no,)
    )
    return await variation_reads(desk, contract, variations)


@router.post(
    LIST, name="contracts_create_variation", status_code=status.HTTP_201_CREATED, **OPTIONS
)
async def create_variation(
    contract_id: uuid.UUID, payload: VariationCreate, desk: VariationsDesk
) -> VariationDetail:
    """A draft, on an active contract (`409 contracts.contract_inactive`)."""
    variation = await Variations(desk).create(contract_id, payload)
    return await variation_read(desk, await desk.to_read(contract_id), variation)


@router.get(
    "/contract-variations/{variation_id}",
    name="contracts_get_variation",
    response_model_exclude_unset=True,
)
async def get_variation(variation_id: uuid.UUID, desk: ReadDesk) -> VariationDetail:
    """Also for its approvers, while they decide."""
    contract, variation = await desk.variation(variation_id)
    return await variation_read(desk, contract, variation)


@router.patch(VARIATION, name="contracts_update_variation", **OPTIONS)
async def update_variation(
    contract_id: uuid.UUID,
    variation_id: uuid.UUID,
    payload: VariationUpdate,
    desk: VariationsDesk,
) -> VariationDetail:
    """While it is a draft or returned (`409 contracts.variation_locked`)."""
    variation = await Variations(desk).update(contract_id, variation_id, payload)
    return await variation_read(desk, await desk.to_read(contract_id), variation)


@router.delete(
    VARIATION,
    name="contracts_delete_variation",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_variation(
    contract_id: uuid.UUID, variation_id: uuid.UUID, desk: VariationsDesk
) -> None:
    """A draft."""
    await Variations(desk).delete(contract_id, variation_id)
