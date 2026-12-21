"""Contracts: `/contracts` (D-130). The scope of the caller's permission says whose."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.modules.contracts.repositories.specs import CONTRACT_SPEC
from app.modules.contracts.routers.common import (
    CONFLICT_RESPONSES,
    ITEM,
    TAGS,
    CreateDesk,
    DeleteDesk,
    ReadDesk,
    UpdateDesk,
    ViewDesk,
)
from app.modules.contracts.schemas.contracts import (
    CustomerContractCreate,
    CustomerContractListItem,
    CustomerContractRead,
    CustomerContractUpdate,
)
from app.modules.contracts.services.contracts import ContractService
from app.modules.contracts.services.views import ContractViews
from app.shared.http import set_location
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(tags=TAGS)
list_query = ListQueryDependency(CONTRACT_SPEC)


@router.get("/contracts", name="contracts_list_contracts", openapi_extra=list_query.openapi_extra)
async def list_contracts(
    desk: ViewDesk,
    query: Annotated[ListQuery, Depends(list_query)],
) -> ListResponse[CustomerContractListItem]:
    """The newest first."""
    page = await desk.page(query)
    return listed(page, await ContractViews(desk).list_items(page.items))


@router.post(
    "/contracts",
    name="contracts_create_contract",
    status_code=status.HTTP_201_CREATED,
    response_model_exclude_unset=True,
    responses=CONFLICT_RESPONSES,
)
async def create_contract(
    payload: CustomerContractCreate,
    desk: CreateDesk,
    request: Request,
    response: Response,
) -> CustomerContractRead:
    """A draft, from a quotation whose current revision the customer accepted or from a tender
    that was awarded: each becomes one contract at most (`409 contracts.already_converted`)."""
    contract = await ContractService(desk).create(payload)
    set_location(request, response, "contracts_get_contract", contract_id=contract.id)
    return await ContractViews(desk).read(contract)


@router.get(ITEM, name="contracts_get_contract", response_model_exclude_unset=True)
async def get_contract(contract_id: uuid.UUID, desk: ReadDesk) -> CustomerContractRead:
    """Also for its approvers, and those of its variations, while they decide."""
    return await ContractViews(desk).read(await desk.to_read(contract_id))


@router.patch(
    ITEM,
    name="contracts_update_contract",
    response_model_exclude_unset=True,
    responses=CONFLICT_RESPONSES,
)
async def update_contract(
    contract_id: uuid.UUID,
    payload: CustomerContractUpdate,
    desk: UpdateDesk,
) -> CustomerContractRead:
    """The owner at any time; its terms while it is a draft or returned."""
    contract = await ContractService(desk).update(contract_id, payload)
    return await ContractViews(desk).read(contract)


@router.delete(
    ITEM,
    name="contracts_delete_contract",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_contract(contract_id: uuid.UUID, desk: DeleteDesk) -> None:
    """A draft, or a rejected one, without documents. `409 contracts.contract_kept` otherwise."""
    await ContractService(desk).delete(contract_id)
