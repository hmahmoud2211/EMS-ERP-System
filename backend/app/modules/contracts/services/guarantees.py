"""A contract's bank guarantees (D-130): advance payment, performance, retention, and warranty
bonds the organization's bank issued to the customer. Its owner is reminded `remind_days_before`
one expires (`reminders`), and the customer gives it back in the end: released, it changes no more.
"""

import uuid
from typing import Any

from app.core.exceptions import FieldErrorCode
from app.modules.contracts import permissions
from app.modules.contracts.enums import GUARANTEED, GuaranteeStatus
from app.modules.contracts.exceptions import ContractError, contract_error
from app.modules.contracts.models import Contract, ContractGuarantee
from app.modules.contracts.schemas.guarantees import (
    GuaranteeCreate,
    GuaranteeRelease,
    GuaranteeUpdate,
)
from app.modules.contracts.services.access import ContractDesk
from app.modules.contracts.services.checks import check_day, invalid, today, touch
from app.shared.repositories.reference import get_currency
from app.shared.services.records import apply, found, merged
from app.shared.services.versioning import ensure_version

_DATES = ("issued_on", "expires_on", "remind_days_before")


class Guarantees:
    def __init__(self, desk: ContractDesk) -> None:
        self.desk = desk
        self.session = desk.session

    async def add(self, contract_id: uuid.UUID, payload: GuaranteeCreate) -> Contract:
        contract = await self._contract(contract_id)
        fields = payload.model_dump()
        fields["currency_code"] = payload.currency_code or contract.currency_code
        await self._check(fields)
        self.session.add(
            ContractGuarantee(
                id=uuid.uuid7(),
                organization_id=contract.organization_id,
                contract_id=contract.id,
                status=GuaranteeStatus.ACTIVE,
                **fields,
            )
        )
        return await self._committed(contract)

    async def update(
        self, contract_id: uuid.UUID, guarantee_id: uuid.UUID, payload: GuaranteeUpdate
    ) -> Contract:
        contract = await self._contract(contract_id)
        guarantee = await self._active(contract, guarantee_id, payload.version)
        changes = payload.changes()
        await self._check({**merged(guarantee, changes, *_DATES), **changes})
        apply(guarantee, changes)
        return await self._committed(contract)

    async def release(
        self, contract_id: uuid.UUID, guarantee_id: uuid.UUID, payload: GuaranteeRelease
    ) -> Contract:
        """Whatever became of the contract."""
        contract = await self.desk.to_change(contract_id, permissions.UPDATE)
        guarantee = await self._active(contract, guarantee_id, payload.version)
        released_on = payload.released_on or today()
        check_day("released_on", released_on, guarantee.issued_on)
        guarantee.status, guarantee.released_on = GuaranteeStatus.RELEASED, released_on
        return await self._committed(contract)

    async def remove(self, contract_id: uuid.UUID, guarantee_id: uuid.UUID) -> Contract:
        """One entered by mistake."""
        contract = await self.desk.to_change(contract_id, permissions.UPDATE)
        guarantee = await self._one(contract, guarantee_id)
        await self.session.delete(guarantee)
        return await self._committed(contract)

    async def _contract(self, contract_id: uuid.UUID) -> Contract:
        """One whose guarantees still matter: not rejected, nor terminated."""
        contract = await self.desk.to_change(contract_id, permissions.UPDATE)
        if contract.status not in GUARANTEED:
            raise contract_error(ContractError.CONTRACT_LOCKED)
        return contract

    async def _check(self, fields: dict[str, Any]) -> None:
        if "currency_code" in fields:
            currency = await get_currency(self.session, fields["currency_code"])
            if currency is None:
                raise invalid("currency_code")
            if not currency.is_active:
                raise invalid("currency_code", FieldErrorCode.INACTIVE_REFERENCE)
        issued_on, expires_on = fields.get("issued_on"), fields.get("expires_on")
        if issued_on is not None and expires_on is not None and expires_on < issued_on:
            raise invalid("expires_on", FieldErrorCode.OUT_OF_RANGE)
        if fields.get("remind_days_before") is not None and expires_on is None:
            raise invalid("expires_on", FieldErrorCode.REQUIRED)

    async def _active(
        self, contract: Contract, guarantee_id: uuid.UUID, version: int
    ) -> ContractGuarantee:
        guarantee = await self._one(contract, guarantee_id)
        ensure_version(guarantee.version, version)
        if guarantee.status != GuaranteeStatus.ACTIVE:
            raise contract_error(ContractError.GUARANTEE_RELEASED)
        return guarantee

    async def _one(self, contract: Contract, guarantee_id: uuid.UUID) -> ContractGuarantee:
        guarantee = await self.desk.guarantees.one(
            ContractGuarantee.id == guarantee_id,
            ContractGuarantee.contract_id == contract.id,
            lock=True,
        )
        return found(guarantee)

    async def _committed(self, contract: Contract) -> Contract:
        touch(contract)
        await self.session.commit()
        await self.session.refresh(contract)
        return contract
