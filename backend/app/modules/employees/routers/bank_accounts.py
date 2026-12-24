"""The accounts an employee is paid to: `/api/v1/employees/{employee_id}/bank-accounts` (D-101).

Restricted data (SECURITY §7): the app keeps none of it on the device.
"""

import uuid

from fastapi import APIRouter, status

from app.core.database import DbSession
from app.modules.employees.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    Box,
    CanManageBankAccounts,
    CanViewBankAccounts,
)
from app.modules.employees.schemas.bank_accounts import (
    BankAccountCreate,
    BankAccountList,
    BankAccountRead,
    BankAccountUpdate,
)
from app.modules.employees.services.bank_accounts import BankAccountService
from app.shared.schemas.bank_accounts import BankAccountNumberRead
from app.shared.schemas.base import ActionRequest

router = APIRouter(prefix="/employees/{employee_id}/bank-accounts", tags=TAGS)
ITEM = "/{bank_account_id}"


@router.get("", name="employees_list_bank_accounts")
async def list_bank_accounts(
    employee_id: uuid.UUID, session: DbSession, access: CanViewBankAccounts, box: Box
) -> BankAccountList:
    accounts = await BankAccountService(session, access, box).of(employee_id)
    return BankAccountList(items=[BankAccountRead.model_validate(account) for account in accounts])


@router.get(
    f"{ITEM}/number", name="employees_get_bank_account_number", responses=CONFLICT_RESPONSES
)
async def get_bank_account_number(
    employee_id: uuid.UUID,
    bank_account_id: uuid.UUID,
    session: DbSession,
    access: CanViewBankAccounts,
    box: Box,
) -> BankAccountNumberRead:
    """The number itself. Every time it is given out is in the audit trail."""
    service = BankAccountService(session, access, box)
    return BankAccountNumberRead(number=await service.number(employee_id, bank_account_id))


@router.post(
    "",
    name="employees_create_bank_account",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_bank_account(
    employee_id: uuid.UUID,
    payload: BankAccountCreate,
    session: DbSession,
    access: CanManageBankAccounts,
    box: Box,
) -> BankAccountRead:
    """Up to five for an employee."""
    account = await BankAccountService(session, access, box).create(employee_id, payload)
    return BankAccountRead.model_validate(account)


@router.patch(ITEM, name="employees_update_bank_account", responses=CONFLICT_RESPONSES)
async def update_bank_account(
    employee_id: uuid.UUID,
    bank_account_id: uuid.UUID,
    payload: BankAccountUpdate,
    session: DbSession,
    access: CanManageBankAccounts,
    *,
    box: Box,
) -> BankAccountRead:
    service = BankAccountService(session, access, box)
    account = await service.update(employee_id, bank_account_id, payload)
    return BankAccountRead.model_validate(account)


@router.post(
    f"{ITEM}/actions/make-primary",
    name="employees_make_bank_account_primary",
    responses=CONFLICT_RESPONSES,
)
async def make_bank_account_primary(
    employee_id: uuid.UUID,
    bank_account_id: uuid.UUID,
    payload: ActionRequest,
    session: DbSession,
    access: CanManageBankAccounts,
    *,
    box: Box,
) -> BankAccountRead:
    """The employee is paid to this one from now on, and not to the other."""
    service = BankAccountService(session, access, box)
    account = await service.make_primary(employee_id, bank_account_id, payload.version)
    return BankAccountRead.model_validate(account)


@router.delete(
    ITEM,
    name="employees_delete_bank_account",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_bank_account(
    employee_id: uuid.UUID,
    bank_account_id: uuid.UUID,
    session: DbSession,
    access: CanManageBankAccounts,
    box: Box,
) -> None:
    """`409 employees.primary_bank_account` for the primary one while there are others."""
    await BankAccountService(session, access, box).delete(employee_id, bank_account_id)
