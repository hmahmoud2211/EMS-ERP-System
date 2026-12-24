"""The accounts suppliers are paid to: `/supplier-bank-accounts` (SoD-09, D-166).

Restricted data (SECURITY §7): the app keeps none of it on the device.
"""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.modules.procurement.repositories.specs import BANK_ACCOUNT_SPEC
from app.modules.procurement.routers.common import CONFLICT_RESPONSES, TAGS, Accounts
from app.modules.procurement.schemas.bank_accounts import (
    SupplierBankAccountCreate,
    SupplierBankAccountRead,
)
from app.modules.procurement.services.views import ProcurementViews
from app.shared.http import set_location
from app.shared.schemas.bank_accounts import BankAccountNumberRead
from app.shared.schemas.base import ActionRequest
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.schemas.second_person import ApproveRequest, RejectRequest
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/supplier-bank-accounts", tags=TAGS)
list_query = ListQueryDependency(BANK_ACCOUNT_SPEC)
ITEM = "/{account_id}"


@router.get(
    "", name="procurement_list_supplier_bank_accounts", openapi_extra=list_query.openapi_extra
)
async def list_accounts(
    accounts: Accounts, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[SupplierBankAccountRead]:
    """The newest first. `status=pending` are those that wait for somebody."""
    page = await accounts.page(query)
    return listed(page, await ProcurementViews(accounts.desk).bank_accounts(page.items))


@router.post(
    "",
    name="procurement_create_supplier_bank_account",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_account(
    payload: SupplierBankAccountCreate, accounts: Accounts, request: Request, response: Response
) -> SupplierBankAccountRead:
    """Asks for it: nothing is paid to it until somebody else approves it. To change an account's
    details, ask for another that `replaces_id` it."""
    account = await accounts.ask(payload)
    set_location(request, response, "procurement_get_supplier_bank_account", account_id=account.id)
    return await ProcurementViews(accounts.desk).bank_account(account)


@router.get(ITEM, name="procurement_get_supplier_bank_account")
async def get_account(account_id: uuid.UUID, accounts: Accounts) -> SupplierBankAccountRead:
    return await ProcurementViews(accounts.desk).bank_account(await accounts.get(account_id))


@router.get(
    f"{ITEM}/number",
    name="procurement_get_supplier_bank_account_number",
    responses=CONFLICT_RESPONSES,
)
async def get_account_number(account_id: uuid.UUID, accounts: Accounts) -> BankAccountNumberRead:
    """The number itself, to compare with what the supplier sent. Every time it is given out is in
    the audit trail."""
    return BankAccountNumberRead(number=await accounts.number(account_id))


@router.post(
    f"{ITEM}/actions/approve",
    name="procurement_approve_supplier_bank_account",
    responses=CONFLICT_RESPONSES,
)
async def approve_account(
    account_id: uuid.UUID, payload: ApproveRequest, accounts: Accounts
) -> SupplierBankAccountRead:
    """It may be paid to from now on, and the one it replaces no more.
    `403 procurement.own_request` for whoever asked for it."""
    account = await accounts.approve(account_id, payload)
    return await ProcurementViews(accounts.desk).bank_account(account)


@router.post(
    f"{ITEM}/actions/reject",
    name="procurement_reject_supplier_bank_account",
    responses=CONFLICT_RESPONSES,
)
async def reject_account(
    account_id: uuid.UUID, payload: RejectRequest, accounts: Accounts
) -> SupplierBankAccountRead:
    """With a note, for whoever asked for it."""
    account = await accounts.reject(account_id, payload)
    return await ProcurementViews(accounts.desk).bank_account(account)


@router.post(
    f"{ITEM}/actions/cancel",
    name="procurement_cancel_supplier_bank_account",
    responses=CONFLICT_RESPONSES,
)
async def cancel_account(
    account_id: uuid.UUID, payload: ActionRequest, accounts: Accounts
) -> SupplierBankAccountRead:
    """By whoever asked for it, while nobody has decided."""
    account = await accounts.cancel(account_id, payload.version)
    return await ProcurementViews(accounts.desk).bank_account(account)


@router.post(
    f"{ITEM}/actions/close",
    name="procurement_close_supplier_bank_account",
    responses=CONFLICT_RESPONSES,
)
async def close_account(
    account_id: uuid.UUID, payload: ActionRequest, accounts: Accounts
) -> SupplierBankAccountRead:
    """Takes an approved account out of use for good."""
    account = await accounts.close(account_id, payload.version)
    return await ProcurementViews(accounts.desk).bank_account(account)
