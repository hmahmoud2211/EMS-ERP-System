"""Which account each role stands for: `/account-roles` (D-095)."""

from fastapi import APIRouter, status

from app.core.database import DbSession
from app.core.exceptions import error_responses
from app.modules.finance.enums import AccountRole
from app.modules.finance.routers.common import TAGS, CanManageAccounts, CanViewAccounts
from app.modules.finance.schemas.accounts import AccountRoleRead, AccountRoleUpdate
from app.modules.finance.services.account_roles import AccountRoleService

router = APIRouter(prefix="/account-roles", tags=TAGS)


@router.get("", name="finance_list_account_roles")
async def list_account_roles(session: DbSession, access: CanViewAccounts) -> list[AccountRoleRead]:
    """Every role that postings may name, with its account, or none yet."""
    return await AccountRoleService(session, access).list()


@router.put("/{role}", name="finance_set_account_role", responses=error_responses(422))
async def set_account_role(
    role: AccountRole, payload: AccountRoleUpdate, session: DbSession, access: CanManageAccounts
) -> AccountRoleRead:
    """An active postable account of one of the role's types."""
    return await AccountRoleService(session, access).replace(role, payload)


@router.delete("/{role}", name="finance_clear_account_role", status_code=status.HTTP_204_NO_CONTENT)
async def clear_account_role(
    role: AccountRole, session: DbSession, access: CanManageAccounts
) -> None:
    """Postings that name the role are refused from then on."""
    await AccountRoleService(session, access).clear(role)
