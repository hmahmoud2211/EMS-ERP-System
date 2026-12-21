"""A contract's billing milestones (D-130): they change while its terms may, and come to its value
before it goes for approval. An accepted variation adds or reduces them (`amendments`, G7). The
advance and the retention are percentages of the contract, not milestones (ACCOUNTING_RULES, from
Phase 7)."""

import uuid
from decimal import Decimal

from sqlalchemy import func, select

from app.core.exceptions import FieldErrorCode
from app.modules.contracts import permissions
from app.modules.contracts.models import Contract, ContractMilestone
from app.modules.contracts.models.contracts import MAX_MILESTONES
from app.modules.contracts.schemas.milestones import MilestoneCreate, MilestoneUpdate
from app.modules.contracts.services.access import ContractDesk
from app.modules.contracts.services.checks import check_editable, invalid, touch
from app.shared.services.records import apply, found
from app.shared.services.versioning import ensure_version


class Milestones:
    def __init__(self, desk: ContractDesk) -> None:
        self.desk = desk
        self.session = desk.session

    async def add(self, contract_id: uuid.UUID, payload: MilestoneCreate) -> Contract:
        contract = await self._editable(contract_id)
        existing = await self.of(contract)
        if len(existing) >= MAX_MILESTONES:
            raise invalid("title", FieldErrorCode.OUT_OF_RANGE)
        self.session.add(
            ContractMilestone(
                id=uuid.uuid7(),
                organization_id=contract.organization_id,
                contract_id=contract.id,
                position=len(existing) + 1,
                **payload.model_dump(),
            )
        )
        return await self._committed(contract)

    async def update(
        self, contract_id: uuid.UUID, milestone_id: uuid.UUID, payload: MilestoneUpdate
    ) -> Contract:
        contract = await self._editable(contract_id)
        milestone = await self._one(contract, milestone_id)
        ensure_version(milestone.version, payload.version)
        apply(milestone, payload.changes())
        return await self._committed(contract)

    async def remove(self, contract_id: uuid.UUID, milestone_id: uuid.UUID) -> Contract:
        """Those after it move up."""
        contract = await self._editable(contract_id)
        milestone = await self._one(contract, milestone_id)
        await self.session.delete(milestone)
        await self.session.flush()
        for position, each in enumerate(await self.of(contract), start=1):
            each.position = position
        return await self._committed(contract)

    async def of(self, contract: Contract) -> list[ContractMilestone]:
        found_ = await self.desk.milestones.all(
            ContractMilestone.contract_id == contract.id,
            order_by=(ContractMilestone.position, ContractMilestone.id),
        )
        return list(found_)

    async def total(self, contract: Contract) -> Decimal:
        statement = select(func.coalesce(func.sum(ContractMilestone.amount), 0)).where(
            ContractMilestone.organization_id == contract.organization_id,
            ContractMilestone.contract_id == contract.id,
        )
        return Decimal(await self.session.scalar(statement) or 0)

    async def _editable(self, contract_id: uuid.UUID) -> Contract:
        contract = await self.desk.to_change(contract_id, permissions.UPDATE)
        check_editable(contract)
        return contract

    async def _one(self, contract: Contract, milestone_id: uuid.UUID) -> ContractMilestone:
        milestone = await self.desk.milestones.one(
            ContractMilestone.id == milestone_id,
            ContractMilestone.contract_id == contract.id,
            lock=True,
        )
        return found(milestone)

    async def _committed(self, contract: Contract) -> Contract:
        touch(contract)
        await self.session.commit()
        await self.session.refresh(contract)
        return contract
