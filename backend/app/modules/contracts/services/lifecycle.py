"""What becomes of an approved contract (D-130, BUSINESS_WORKFLOWS A7): both sides sign it, it is
carried out to completion, from which its warranty runs, or it is terminated early, and why. The
days are when those happened: never in the future, nor before what they follow."""

import uuid

from app.modules.contracts import permissions
from app.modules.contracts.enums import CONTRACT as MACHINE
from app.modules.contracts.models import Contract
from app.modules.contracts.schemas.contracts import (
    ContractComplete,
    ContractSign,
    ContractTerminate,
)
from app.modules.contracts.services.access import ContractDesk
from app.modules.contracts.services.checks import check_day, today
from app.shared.services.dates import add_months


class ContractLifecycle:
    def __init__(self, desk: ContractDesk) -> None:
        self.desk = desk
        self.session = desk.session

    async def sign(self, contract_id: uuid.UUID, payload: ContractSign) -> Contract:
        contract = await self._changing(contract_id, payload.version)
        status = MACHINE.target("sign", contract.status)
        signed_on = payload.signed_on or today()
        approved_on = contract.approved_at.date() if contract.approved_at else None
        check_day("signed_on", signed_on, approved_on)
        contract.status, contract.signed_on = status, signed_on
        return await self._committed(contract)

    async def complete(self, contract_id: uuid.UUID, payload: ContractComplete) -> Contract:
        contract = await self._changing(contract_id, payload.version)
        status = MACHINE.target("complete", contract.status)
        completed_on = payload.completed_on or today()
        check_day("completed_on", completed_on, contract.signed_on)
        contract.status, contract.completed_on = status, completed_on
        contract.warranty_ends_on = add_months(completed_on, contract.warranty_months)
        return await self._committed(contract)

    async def terminate(self, contract_id: uuid.UUID, payload: ContractTerminate) -> Contract:
        contract = await self._changing(contract_id, payload.version)
        status = MACHINE.target("terminate", contract.status)
        terminated_on = payload.terminated_on or today()
        approved_on = contract.approved_at.date() if contract.approved_at else None
        check_day("terminated_on", terminated_on, contract.signed_on or approved_on)
        contract.status, contract.terminated_on = status, terminated_on
        contract.termination_reason = payload.reason
        return await self._committed(contract)

    async def _changing(self, contract_id: uuid.UUID, version: int) -> Contract:
        return await self.desk.to_change(contract_id, permissions.UPDATE, version)

    async def _committed(self, contract: Contract) -> Contract:
        await self.session.commit()
        await self.session.refresh(contract)
        return contract
