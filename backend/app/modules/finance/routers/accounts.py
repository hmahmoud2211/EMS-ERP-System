"""The chart of accounts: `/accounts` (D-095)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.core.exceptions import error_responses
from app.modules.finance.repositories.specs import ACCOUNT_SPEC
from app.modules.finance.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanManageAccounts,
    CanViewAccounts,
)
from app.modules.finance.schemas.accounts import AccountCreate, AccountRead, AccountUpdate
from app.modules.finance.services.accounts import AccountService
from app.shared.http import set_location
from app.shared.schemas.base import ActionRequest
from app.shared.schemas.pagination import ListResponse
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/accounts", tags=TAGS)
list_query = ListQueryDependency(ACCOUNT_SPEC)
ITEM = "/{account_id}"


@router.get("", name="finance_list_accounts", openapi_extra=list_query.openapi_extra)
async def list_accounts(
    session: DbSession, access: CanViewAccounts, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[AccountRead]:
    """Filter on `parent_id__isnull=true` for the top level, or `parent_id=<id>` for what is under
    an account. Entries use the active postable ones."""
    page = await AccountService(session, access).page(query)
    return ListResponse[AccountRead].from_page(page, AccountRead)


@router.get(ITEM, name="finance_get_account")
async def get_account(
    account_id: uuid.UUID, session: DbSession, access: CanViewAccounts
) -> AccountRead:
    return AccountRead.model_validate(await AccountService(session, access).get(account_id))


@router.post(
    "",
    name="finance_create_account",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_account(
    payload: AccountCreate,
    session: DbSession,
    access: CanManageAccounts,
    request: Request,
    response: Response,
) -> AccountRead:
    account = await AccountService(session, access).create(payload)
    set_location(request, response, "finance_get_account", account_id=account.id)
    return AccountRead.model_validate(account)


@router.patch(ITEM, name="finance_update_account", responses=CONFLICT_RESPONSES)
async def update_account(
    account_id: uuid.UUID, payload: AccountUpdate, session: DbSession, access: CanManageAccounts
) -> AccountRead:
    """Changing `parent_id` moves the account with everything under it. `409
    finance.account_in_use` for `is_postable` or `currency_code` once an entry has used it."""
    account = await AccountService(session, access).update(account_id, payload)
    return AccountRead.model_validate(account)


@router.post(
    f"{ITEM}/actions/activate", name="finance_activate_account", responses=CONFLICT_RESPONSES
)
async def activate_account(
    account_id: uuid.UUID, payload: ActionRequest, session: DbSession, access: CanManageAccounts
) -> AccountRead:
    """The account above it must be active."""
    account = await AccountService(session, access).activate(account_id, payload.version)
    return AccountRead.model_validate(account)


@router.post(
    f"{ITEM}/actions/deactivate", name="finance_deactivate_account", responses=CONFLICT_RESPONSES
)
async def deactivate_account(
    account_id: uuid.UUID, payload: ActionRequest, session: DbSession, access: CanManageAccounts
) -> AccountRead:
    """Refused while active accounts are under it, or a role stands for it."""
    account = await AccountService(session, access).deactivate(account_id, payload.version)
    return AccountRead.model_validate(account)


@router.delete(
    ITEM,
    name="finance_delete_account",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=error_responses(409),
)
async def delete_account(
    account_id: uuid.UUID, session: DbSession, access: CanManageAccounts
) -> None:
    """Only an account that nothing refers to can be deleted; otherwise deactivate it."""
    await AccountService(session, access).delete(account_id)
