"""The accounts an employee is paid to (D-101).

One of them is primary as long as there are any: the first, until another is made so. A number is
written once, with the account. Reading it is a request of its own, and each one is recorded.
"""

import uuid
from collections.abc import Mapping
from typing import Any, ClassVar

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, ErrorCode
from app.core.permissions import AccessContext
from app.modules.employees.exceptions import EmployeesError, employees_error
from app.modules.employees.models import BankAccount
from app.modules.employees.models.bank_accounts import NUMBER_ENDING_LENGTH
from app.modules.employees.services.own import OwnRecord
from app.modules.employees.services.parts import PartService
from app.modules.employees.services.sealed import ACCOUNT_NUMBER
from app.shared.services.audit import record_event
from app.shared.services.encryption import SecretBox
from app.shared.services.versioning import ensure_version


def number_ending(number: str) -> str | None:
    """Its last characters, if most of it stays hidden."""
    long_enough = len(number) >= 2 * NUMBER_ENDING_LENGTH
    return number[-NUMBER_ENDING_LENGTH:] if long_enough else None


class BankAccountService(PartService[BankAccount]):
    model = BankAccount
    limit = 5
    order_by = (BankAccount.is_primary.desc(),)
    constraints: ClassVar[Mapping[str, str]] = {
        "fk_employee_bank_accounts_currency_code_currencies": "currency_code"
    }

    def __init__(
        self, session: AsyncSession, access: AccessContext | OwnRecord, box: SecretBox
    ) -> None:
        super().__init__(session, access)
        self.box = box

    async def number(self, employee_id: uuid.UUID, account_id: uuid.UUID) -> str:
        await self.ensure_reached(employee_id)
        account = await self._part(employee_id, account_id)
        number = ACCOUNT_NUMBER.open(self.box, account.id, account.number_sealed)
        record_event(
            self.session,
            "employees.bank_account.number_viewed",
            organization_id=self.scope.organization_id,
            entity_type="employees.bank_account",
            entity_id=account_id,
            details={"employee_id": employee_id},
        )
        await self.session.commit()
        return number

    async def make_primary(
        self, employee_id: uuid.UUID, account_id: uuid.UUID, version: int
    ) -> BankAccount:
        await self.lock(employee_id)
        account = await self._part(employee_id, account_id)
        ensure_version(account.version, version)
        if account.is_primary:
            raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
        for other in await self._of(employee_id):
            other.is_primary = False
        await self.session.flush()  # There is never more than one, not even for a moment.
        account.is_primary = True
        return await self._saved(account)

    async def delete(self, employee_id: uuid.UUID, part_id: uuid.UUID) -> None:
        """The primary one goes last."""
        await self.lock(employee_id)
        accounts = await self._of(employee_id)
        if len(accounts) > 1 and any(each.id == part_id and each.is_primary for each in accounts):
            raise employees_error(EmployeesError.PRIMARY_BANK_ACCOUNT)
        await super().delete(employee_id, part_id)

    async def _write(self, part: Any, changes: dict[str, Any]) -> None:
        if "number" in changes:  # A new account's.
            number: str = changes.pop("number")
            changes["number_sealed"] = ACCOUNT_NUMBER.seal(self.box, part.id, number)
            changes["number_ending"] = number_ending(number)
            changes["is_primary"] = not await self._of(part.employee_id)
        await super()._write(part, changes)
