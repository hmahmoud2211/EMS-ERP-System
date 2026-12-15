"""Which account each role stands for (ACCOUNTING_RULES §2, D-095).

Postings name accounts by role. An organization maps the roles its postings use: one without an
account refuses the posting that names it, not the others.
"""

import uuid
from collections.abc import Mapping

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.core.permissions import AccessContext
from app.modules.finance.enums import AccountRole, AccountType
from app.modules.finance.models import Account, AccountRoleMapping
from app.modules.finance.repositories.records import RecordRepository
from app.modules.finance.roles import ROLE_TYPES
from app.modules.finance.schemas.accounts import (
    AccountRoleRead,
    AccountRoleUpdate,
    AccountSummary,
)
from app.modules.finance.services.common import FinanceService, invalid, problem
from app.shared.services.records import ReferenceCheck


class AccountRoleService(FinanceService):
    def __init__(self, session: AsyncSession, access: AccessContext) -> None:
        super().__init__(session, access)
        self.mappings = RecordRepository(session, AccountRoleMapping, self.organization_id)
        self.accounts = RecordRepository(session, Account, self.organization_id)

    async def list(self) -> list[AccountRoleRead]:
        """Every role, in the order of the catalogue, with its account or none."""
        rows = (await self.session.execute(self.mappings.scoped())).scalars()
        by_role = {row.role: row.account_id for row in rows}
        accounts = await self.accounts.among(set(by_role.values()))
        return [self._read(role, _of(accounts, by_role.get(role))) for role in AccountRole]

    async def replace(self, role: AccountRole, payload: AccountRoleUpdate) -> AccountRoleRead:
        # The lock an account's changes take too: it can't stop being usable meanwhile.
        await self.one_at_a_time("accounts")
        account = await self._usable(role, payload)
        mapping = await self.mappings.one(AccountRoleMapping.role == role, lock=True)
        if mapping is None:
            mapping = AccountRoleMapping(organization_id=self.organization_id, role=role)
            self.session.add(mapping)
        mapping.account_id = account.id
        await self.session.commit()
        return self._read(role, account)

    async def clear(self, role: AccountRole) -> None:
        """Postings that name the role are refused from then on."""
        mapping = await self.mappings.one(AccountRoleMapping.role == role, lock=True)
        if mapping is None:
            raise AppError(ErrorCode.NOT_FOUND)
        await self.session.delete(mapping)
        await self.session.commit()

    async def _usable(self, role: AccountRole, payload: AccountRoleUpdate) -> Account:
        references = ReferenceCheck()
        account = references.check("account_id", await self.accounts.get(payload.account_id))
        references.raise_if_any()
        assert account is not None  # noqa: S101  # Checked just above.
        choice = FieldErrorCode.INVALID_CHOICE
        fits = AccountType(account.account_type) in ROLE_TYPES[role]
        invalid(
            None if account.is_postable else problem("account_id", choice, "not_postable"),
            None if fits else field_detail("account_id", choice),
        )
        return account

    @staticmethod
    def _read(role: AccountRole, account: Account | None) -> AccountRoleRead:
        summary = AccountSummary.model_validate(account) if account else None
        return AccountRoleRead(role=role, account_types=list(ROLE_TYPES[role]), account=summary)


def _of(accounts: Mapping[uuid.UUID, Account], account_id: uuid.UUID | None) -> Account | None:
    return accounts.get(account_id) if account_id else None
