"""Variation orders (D-130, BUSINESS_WORKFLOWS G1 and G2): raised while a contract is active, they
change its value, its end, or both. Their text and figures change until they go for internal
approval, or once they came back. The cost estimate is for those whose `contracts.financials.view`
covers the contract's owner."""

import uuid
from typing import Any

from sqlalchemy import func, select

from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.contracts import permissions
from app.modules.contracts.enums import VARIATION_EDITABLE, VariationStatus
from app.modules.contracts.exceptions import ContractError, contract_error
from app.modules.contracts.models import Contract, ContractVariation
from app.modules.contracts.schemas.variations import VariationCreate, VariationUpdate
from app.modules.contracts.services.access import ContractDesk
from app.modules.contracts.services.checks import check_active, invalid
from app.shared.services.records import apply


class Variations:
    def __init__(self, desk: ContractDesk) -> None:
        self.desk = desk
        self.session = desk.session

    async def create(self, contract_id: uuid.UUID, payload: VariationCreate) -> ContractVariation:
        contract = await self.desk.to_change(contract_id, permissions.VARIATIONS_MANAGE)
        check_active(contract)
        fields = payload.model_dump()
        if payload.amount == 0 and payload.extension_days == 0:
            raise invalid("amount", FieldErrorCode.OUT_OF_RANGE)
        await self._check_estimate(contract, fields)
        variation = ContractVariation(
            id=uuid.uuid7(),
            organization_id=contract.organization_id,
            contract_id=contract.id,
            variation_no=await self._next_no(contract),
            status=VariationStatus.DRAFT,
            **fields,
        )
        self.session.add(variation)
        return await self._committed(variation)

    async def update(
        self, contract_id: uuid.UUID, variation_id: uuid.UUID, payload: VariationUpdate
    ) -> ContractVariation:
        contract, variation = await self.desk.variation_to_change(
            contract_id, variation_id, permissions.VARIATIONS_MANAGE, payload.version
        )
        check_active(contract)
        if variation.status not in VARIATION_EDITABLE:
            raise contract_error(ContractError.VARIATION_LOCKED)
        changes = payload.changes()
        await self._check_estimate(contract, changes)
        apply(variation, changes)
        if variation.amount == 0 and variation.extension_days == 0:
            raise invalid("amount", FieldErrorCode.OUT_OF_RANGE)
        return await self._committed(variation)

    async def delete(self, contract_id: uuid.UUID, variation_id: uuid.UUID) -> None:
        """A draft that never went for approval, or was withdrawn."""
        _, variation = await self.desk.variation_to_change(
            contract_id, variation_id, permissions.VARIATIONS_MANAGE
        )
        if variation.status != VariationStatus.DRAFT:
            raise contract_error(ContractError.VARIATION_LOCKED)
        await self.session.delete(variation)
        await self.session.commit()

    async def _check_estimate(self, contract: Contract, fields: dict[str, Any]) -> None:
        """Only those who may see it write a cost estimate."""
        if fields.get("cost_estimate") is None:
            return
        if not await self.desk.may(permissions.FINANCIALS_VIEW, contract.id):
            raise AppError(ErrorCode.PERMISSION_DENIED)

    async def _next_no(self, contract: Contract) -> int:
        statement = select(func.coalesce(func.max(ContractVariation.variation_no), 0)).where(
            ContractVariation.organization_id == contract.organization_id,
            ContractVariation.contract_id == contract.id,
        )
        return int(await self.session.scalar(statement) or 0) + 1

    async def _committed(self, variation: ContractVariation) -> ContractVariation:
        await self.session.commit()
        await self.session.refresh(variation)
        return variation
