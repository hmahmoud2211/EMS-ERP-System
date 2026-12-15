"""The chart of accounts (ACCOUNTING_RULES §2, D-095): a tree whose leaves take the entries.

An account under another has its type, and only one that isn't postable has any under it. Once an
entry uses an account, what its lines rely on is fixed. Changes run one at a time, since the tree's
rules depend on several rows at once.
"""

import uuid
from collections.abc import Mapping
from typing import Any, Final

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.error_handlers import field_detail
from app.core.exceptions import ErrorDetail, FieldErrorCode
from app.core.permissions import AccessContext
from app.modules.finance.enums import SUBTYPES, AccountType
from app.modules.finance.exceptions import FinanceError, finance_error
from app.modules.finance.models import Account, AccountRoleMapping, JournalLine
from app.modules.finance.repositories.records import RecordRepository
from app.modules.finance.schemas.accounts import AccountCreate, AccountUpdate
from app.modules.finance.services.common import (
    NAMES,
    FinanceService,
    changes_any,
    currency_problem,
    invalid,
    problem,
)
from app.modules.organizations.interface import RecordStatus
from app.shared.services.integrity import delete_unreferenced, guarded_write
from app.shared.services.query import ListQuery, Page
from app.shared.services.records import (
    ReferenceCheck,
    apply,
    change_status,
    ensure_named,
    found,
    merged,
)
from app.shared.services.tree import is_within, move_subtree, path_under
from app.shared.services.versioning import ensure_version

_CONSTRAINTS: Final = {"uq_accounts_organization_id_code": "code"}


def subtype_problem(values: Mapping[str, Any]) -> ErrorDetail | None:
    """A postable account has a subtype, and any subtype fits the type."""
    subtype = values["subtype"]
    if subtype is None:
        missing = values["is_postable"]
        return field_detail("subtype", FieldErrorCode.REQUIRED) if missing else None
    if subtype in SUBTYPES[AccountType(values["account_type"])]:
        return None
    return field_detail("subtype", FieldErrorCode.INVALID_CHOICE)


class AccountService(FinanceService):
    def __init__(self, session: AsyncSession, access: AccessContext) -> None:
        super().__init__(session, access)
        parent = selectinload(Account.parent)
        self.accounts = RecordRepository(session, Account, self.organization_id, parent)
        self.lines = RecordRepository(session, JournalLine, self.organization_id)
        self.roles = RecordRepository(session, AccountRoleMapping, self.organization_id)

    async def page(self, query: ListQuery) -> Page[Account]:
        return await self.accounts.page(query)

    async def get(self, account_id: uuid.UUID) -> Account:
        return found(await self.accounts.get(account_id))

    async def create(self, payload: AccountCreate) -> Account:
        await self.one_at_a_time("accounts")
        values = payload.model_dump()
        ensure_named(values, *NAMES)
        parent = await self._parent(payload.parent_id, payload.account_type)
        invalid(
            subtype_problem(values), await currency_problem(self.session, payload.currency_code)
        )
        account_id = uuid.uuid7()
        account = Account(
            id=account_id,
            organization_id=self.organization_id,
            path=path_under(parent, account_id),
            **values,
        )
        async with guarded_write(self.session, _CONSTRAINTS):
            self.session.add(account)
        return await self._committed(account_id)

    async def update(self, account_id: uuid.UUID, payload: AccountUpdate) -> Account:
        account = await self._to_change(account_id)
        ensure_version(account.version, payload.version)
        changes = payload.changes()
        ensure_named(merged(account, changes, *NAMES), *NAMES)
        await self._check_changes(account, changes)
        old_path = account.path
        moved = changes_any(account, changes, ("parent_id",))
        if moved:
            parent = await self._parent(changes["parent_id"], AccountType(account.account_type))
            if parent is not None and is_within(parent, account):
                raise finance_error(FinanceError.HIERARCHY_CYCLE)
            changes["path"] = path_under(parent, account.id)
        async with guarded_write(self.session, _CONSTRAINTS):
            apply(account, changes)
            if moved:
                organization_id, path = self.organization_id, changes["path"]
                await move_subtree(self.session, Account, organization_id, old_path, path)
        return await self._committed(account_id)

    async def activate(self, account_id: uuid.UUID, version: int) -> Account:
        account = await self._to_change(account_id)
        blocker = None
        if account.parent is not None and account.parent.status != RecordStatus.ACTIVE:
            blocker = finance_error(FinanceError.PARENT_INACTIVE)
        change_status(account, RecordStatus.ACTIVE, version, blocker)
        return await self._committed(account_id)

    async def deactivate(self, account_id: uuid.UUID, version: int) -> Account:
        """Refused while active accounts are under it, or a role stands for it."""
        account = await self._to_change(account_id)
        blocker = None
        under = Account.parent_id == account_id, Account.status == RecordStatus.ACTIVE
        if await self.accounts.any(*under) or await self._has_a_role(account_id):
            blocker = finance_error(FinanceError.ACTIVE_DEPENDENTS)
        change_status(account, RecordStatus.INACTIVE, version, blocker)
        return await self._committed(account_id)

    async def delete(self, account_id: uuid.UUID) -> None:
        """Only one that nothing refers to; otherwise deactivate it."""
        account = await self._to_change(account_id)
        await delete_unreferenced(self.session, account)
        await self.session.commit()

    async def _to_change(self, account_id: uuid.UUID) -> Account:
        """Locked: a posting that is using it finishes first, and a later one sees the change."""
        await self.one_at_a_time("accounts")
        return found(await self.accounts.get(account_id, lock=True))

    async def _parent(
        self, parent_id: uuid.UUID | None, account_type: AccountType
    ) -> Account | None:
        if parent_id is None:
            return None
        references = ReferenceCheck()
        parent = references.check("parent_id", await self.accounts.get(parent_id))
        references.raise_if_any()
        assert parent is not None  # noqa: S101  # Checked just above.
        choice = FieldErrorCode.INVALID_CHOICE
        invalid(
            problem("parent_id", choice, "parent_postable") if parent.is_postable else None,
            problem("account_type", choice, "parent_type")
            if parent.account_type != account_type
            else None,
        )
        return parent

    async def _check_changes(self, account: Account, changes: Mapping[str, Any]) -> None:
        values = merged(account, changes, "account_type", "subtype", "is_postable")
        becomes_postable = values["is_postable"] and not account.is_postable
        has_children = becomes_postable and await self.accounts.any(Account.parent_id == account.id)
        choice = FieldErrorCode.INVALID_CHOICE
        currency_code = changes.get("currency_code")
        invalid(
            subtype_problem(values),
            problem("is_postable", choice, "has_children") if has_children else None,
            await currency_problem(self.session, currency_code)
            if currency_code != account.currency_code
            else None,
        )
        fixed = changes_any(account, changes, ("is_postable", "currency_code"))
        if fixed and await self.lines.any(JournalLine.account_id == account.id):
            raise finance_error(FinanceError.ACCOUNT_IN_USE)
        if not values["is_postable"] and await self._has_a_role(account.id):
            raise finance_error(FinanceError.ACTIVE_DEPENDENTS)

    async def _has_a_role(self, account_id: uuid.UUID) -> bool:
        return await self.roles.any(AccountRoleMapping.account_id == account_id)

    async def _committed(self, account_id: uuid.UUID) -> Account:
        await self.session.commit()
        return await self.get(account_id)
