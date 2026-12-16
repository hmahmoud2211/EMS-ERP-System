"""An employee's contracts: `/api/v1/employees/{employee_id}/contracts` (D-100)."""

import uuid

from fastapi import APIRouter, Request, Response, status

from app.core.database import DbSession
from app.modules.employees.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanManageContracts,
    CanViewContracts,
)
from app.modules.employees.schemas.contracts import (
    ContractCreate,
    ContractList,
    ContractRead,
    ContractUpdate,
)
from app.modules.employees.services.contracts import ContractService
from app.shared.http import set_location

router = APIRouter(prefix="/employees/{employee_id}/contracts", tags=TAGS)
ITEM = "/{contract_id}"


@router.get("", name="employees_list_contracts")
async def list_contracts(
    employee_id: uuid.UUID, session: DbSession, access: CanViewContracts
) -> ContractList:
    contracts = await ContractService(session, access).of(employee_id)
    return ContractList(items=[ContractRead.model_validate(contract) for contract in contracts])


@router.get(ITEM, name="employees_get_contract")
async def get_contract(
    employee_id: uuid.UUID, contract_id: uuid.UUID, session: DbSession, access: CanViewContracts
) -> ContractRead:
    contract = await ContractService(session, access).contract(employee_id, contract_id)
    return ContractRead.model_validate(contract)


@router.post(
    "",
    name="employees_create_contract",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_contract(
    employee_id: uuid.UUID,
    payload: ContractCreate,
    session: DbSession,
    access: CanManageContracts,
    *,
    request: Request,
    response: Response,
) -> ContractRead:
    """`409 employees.contract_overlap` while another one is in force on any of its days: end that
    one first, with its `ended_on`."""
    contract = await ContractService(session, access).create(employee_id, payload)
    ids = {"employee_id": employee_id, "contract_id": contract.id}
    set_location(request, response, "employees_get_contract", **ids)
    return ContractRead.model_validate(contract)


@router.patch(ITEM, name="employees_update_contract", responses=CONFLICT_RESPONSES)
async def update_contract(
    employee_id: uuid.UUID,
    contract_id: uuid.UUID,
    payload: ContractUpdate,
    session: DbSession,
    access: CanManageContracts,
) -> ContractRead:
    """For corrections, and to end it early with `ended_on`. New terms are a new contract."""
    contract = await ContractService(session, access).update(employee_id, contract_id, payload)
    return ContractRead.model_validate(contract)


@router.delete(ITEM, name="employees_delete_contract", status_code=status.HTTP_204_NO_CONTENT)
async def delete_contract(
    employee_id: uuid.UUID, contract_id: uuid.UUID, session: DbSession, access: CanManageContracts
) -> None:
    """For one entered by mistake. One that is over is kept."""
    await ContractService(session, access).delete(employee_id, contract_id)
