"""The accounts suppliers are paid to (SoD-09, D-166).

One person asks for an account, and somebody else approves it: only then may it be paid to. An
account's details never change. Other details are another account, which may take the place of an
approved one: that one is paid to until the new one is approved, and never after it. Reading a
number is a request of its own, and each one is recorded.
"""

import uuid
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, ErrorCode
from app.core.permissions import AccessContext
from app.modules.organizations.interface import RecordStatus
from app.modules.procurement.exceptions import ProcurementError, procurement_error
from app.modules.procurement.models import SupplierBankAccount
from app.modules.procurement.models.bank_accounts import SUPPLIER_BANK_ACCOUNT
from app.modules.procurement.schemas.bank_accounts import SupplierBankAccountCreate
from app.modules.procurement.services.desk import SupplierDesk, invalid
from app.modules.procurement.services.sealed import ACCOUNT_NUMBER
from app.shared.models.bank_accounts import number_ending
from app.shared.models.second_person import DecisionStatus
from app.shared.repositories.records import RecordRepository
from app.shared.schemas.second_person import ApproveRequest, RejectRequest
from app.shared.services import second_person
from app.shared.services.audit import record_event
from app.shared.services.currencies import check_currency
from app.shared.services.encryption import SecretBox
from app.shared.services.integrity import guarded_write
from app.shared.services.query import ListQuery, Page
from app.shared.services.records import found, organization_wide_scope
from app.shared.services.versioning import ensure_version

# In use, or asked for. Far more than a supplier has.
MAX_ACCOUNTS: Final = 20
IN_USE: Final = (DecisionStatus.PENDING, DecisionStatus.APPROVED)
CONSTRAINTS: Final = {"uq_supplier_bank_accounts_replaces": "replaces_id"}


class SupplierBankAccountService:
    def __init__(self, session: AsyncSession, access: AccessContext, box: SecretBox) -> None:
        organization_wide_scope(access)
        self.session = session
        self.box = box
        self.desk = SupplierDesk(session, access)
        self.accounts = RecordRepository(session, SupplierBankAccount, access.organization_id)

    async def page(self, query: ListQuery) -> Page[SupplierBankAccount]:
        return await self.accounts.page(query)

    async def get(self, account_id: uuid.UUID) -> SupplierBankAccount:
        return found(await self.accounts.get(account_id))

    async def number(self, account_id: uuid.UUID) -> str:
        account = await self.get(account_id)
        number = ACCOUNT_NUMBER.open(self.box, account.id, account.number_sealed)
        record_event(
            self.session,
            f"{SUPPLIER_BANK_ACCOUNT}.number_viewed",
            organization_id=self.desk.organization_id,
            entity_type=SUPPLIER_BANK_ACCOUNT,
            entity_id=account_id,
            details={"supplier_id": account.supplier_id},
        )
        await self.session.commit()
        return number

    async def ask(self, payload: SupplierBankAccountCreate) -> SupplierBankAccount:
        """Waits for somebody else. Nothing is paid to it until then."""
        supplier = await self.desk.named(payload.supplier_id)
        await check_currency(self.session, payload.currency_code)
        of_supplier = SupplierBankAccount.supplier_id == supplier.id
        used = await self.accounts.all(of_supplier, SupplierBankAccount.status.in_(IN_USE))
        if len(used) >= MAX_ACCOUNTS:
            raise procurement_error(ProcurementError.LIST_FULL)
        if payload.replaces_id is not None and not any(
            each.id == payload.replaces_id and each.status == DecisionStatus.APPROVED
            for each in used
        ):
            raise invalid("replaces_id")
        account_id = uuid.uuid7()
        async with guarded_write(self.session, CONSTRAINTS):
            self.session.add(
                SupplierBankAccount(
                    id=account_id,
                    organization_id=self.desk.organization_id,
                    requested_by_id=self.desk.user_id,
                    number_sealed=ACCOUNT_NUMBER.seal(self.box, account_id, payload.number),
                    number_ending=number_ending(payload.number),
                    **payload.model_dump(exclude={"number"}),
                )
            )
        return await self._committed(account_id)

    async def approve(self, account_id: uuid.UUID, payload: ApproveRequest) -> SupplierBankAccount:
        account = await self._to_decide(account_id, payload.version)
        self._decide(account, payload.version, DecisionStatus.APPROVED, payload.note)
        supplier = await self.desk.to_read(account.supplier_id)
        if supplier.status != RecordStatus.ACTIVE:
            raise procurement_error(ProcurementError.SUPPLIER_INACTIVE)
        if account.replaces_id is not None:
            replaced = await self._locked(account.replaces_id)
            if replaced.status == DecisionStatus.APPROVED:
                replaced.status = DecisionStatus.CLOSED
        return await self._committed(account_id)

    async def reject(self, account_id: uuid.UUID, payload: RejectRequest) -> SupplierBankAccount:
        account = await self._to_decide(account_id, payload.version)
        self._decide(account, payload.version, DecisionStatus.REJECTED, payload.note)
        return await self._committed(account_id)

    async def cancel(self, account_id: uuid.UUID, version: int) -> SupplierBankAccount:
        account = await self._to_decide(account_id, version)
        refusal = procurement_error(ProcurementError.NOT_OWN_REQUEST)
        second_person.withdraw(account, self.desk.user_id, version, not_own_request=refusal)
        return await self._committed(account_id)

    async def close(self, account_id: uuid.UUID, version: int) -> SupplierBankAccount:
        """Takes it out of use for good. One person is enough: it only stops payments."""
        account = await self._to_decide(account_id, version)
        if account.status != DecisionStatus.APPROVED:
            raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
        account.status = DecisionStatus.CLOSED
        return await self._committed(account_id)

    def _decide(
        self, account: SupplierBankAccount, version: int, status: DecisionStatus, note: str | None
    ) -> None:
        refusal = procurement_error(ProcurementError.OWN_REQUEST)
        second_person.decide(account, self.desk.user_id, version, status, note, own_request=refusal)

    async def _to_decide(self, account_id: uuid.UUID, version: int) -> SupplierBankAccount:
        """The supplier first, so that two decisions about its accounts take turns."""
        await self.desk.to_change((await self.get(account_id)).supplier_id)
        account = await self._locked(account_id)
        ensure_version(account.version, version)
        return account

    async def _locked(self, account_id: uuid.UUID) -> SupplierBankAccount:
        return found(await self.accounts.get(account_id, lock=True))

    async def _committed(self, account_id: uuid.UUID) -> SupplierBankAccount:
        await self.session.commit()
        return await self.get(account_id)
