"""The customer's answer to an approved variation (D-130, BUSINESS_WORKFLOWS G4 to G7). Accepted,
it amends the contract at once: its value moves by the variation's amount and its end by its days,
and a record of the amendment keeps what they were. More value adds a milestone, due when the
variation says; less value reduces the milestones from the last one back, and takes off those it
uses up. The amendment is announced for the projects module (G6, from Phase 5).
"""

import uuid
from datetime import timedelta
from decimal import Decimal

from sqlalchemy import func, select

from app.modules.contracts import permissions
from app.modules.contracts.enums import VARIATION as MACHINE
from app.modules.contracts.events import CONTRACT_AMENDED, ContractAmended
from app.modules.contracts.exceptions import ContractError, contract_error
from app.modules.contracts.models import (
    Contract,
    ContractAmendment,
    ContractMilestone,
    ContractVariation,
)
from app.modules.contracts.schemas.variations import VariationAnswer
from app.modules.contracts.services.access import ContractDesk
from app.modules.contracts.services.checks import check_active, check_day, today
from app.modules.contracts.services.milestones import Milestones
from app.shared.services.outbox import emit


class VariationAnswers:
    def __init__(self, desk: ContractDesk) -> None:
        self.desk = desk
        self.session = desk.session

    async def accept(
        self, contract_id: uuid.UUID, variation_id: uuid.UUID, payload: VariationAnswer
    ) -> ContractVariation:
        contract, variation = await self._answering(contract_id, variation_id, payload)
        variation.status = MACHINE.target("accept", variation.status)
        await self._amend(contract, variation)
        return await self._committed(variation)

    async def decline(
        self, contract_id: uuid.UUID, variation_id: uuid.UUID, payload: VariationAnswer
    ) -> ContractVariation:
        _, variation = await self._answering(contract_id, variation_id, payload)
        variation.status = MACHINE.target("decline", variation.status)
        return await self._committed(variation)

    async def _answering(
        self, contract_id: uuid.UUID, variation_id: uuid.UUID, payload: VariationAnswer
    ) -> tuple[Contract, ContractVariation]:
        contract, variation = await self.desk.variation_to_change(
            contract_id, variation_id, permissions.AMENDMENTS_MANAGE, payload.version
        )
        check_active(contract)
        answered_on = payload.answered_on or today()
        approved_on = variation.approved_at.date() if variation.approved_at else None
        check_day("answered_on", answered_on, approved_on)
        variation.answered_on, variation.answer_note = answered_on, payload.note
        return contract, variation

    async def _amend(self, contract: Contract, variation: ContractVariation) -> None:
        value_before, ends_on_before = contract.value, contract.ends_on
        value_after = value_before + variation.amount
        if value_after < 0:
            raise contract_error(ContractError.VALUE_TOO_LOW)
        await self._rebill(contract, variation)
        contract.value = value_after
        if ends_on_before is not None and variation.extension_days:
            contract.ends_on = ends_on_before + timedelta(days=variation.extension_days)
        amendment = ContractAmendment(
            id=uuid.uuid7(),
            organization_id=contract.organization_id,
            contract_id=contract.id,
            amendment_no=await self._next_no(contract),
            variation_id=variation.id,
            value_before=value_before,
            value_after=value_after,
            ends_on_before=ends_on_before,
            ends_on_after=contract.ends_on,
            made_on=variation.answered_on or today(),
        )
        self.session.add(amendment)
        await emit(
            self.session,
            CONTRACT_AMENDED,
            ContractAmended(contract_id=contract.id, amendment_id=amendment.id),
            aggregate_id=contract.id,
            organization_id=contract.organization_id,
        )

    async def _rebill(self, contract: Contract, variation: ContractVariation) -> None:
        """G7: the milestones come to the new value."""
        milestones = await Milestones(self.desk).of(contract)
        if variation.amount > 0:
            self.session.add(
                ContractMilestone(
                    id=uuid.uuid7(),
                    organization_id=contract.organization_id,
                    contract_id=contract.id,
                    position=len(milestones) + 1,
                    title=variation.title,
                    amount=variation.amount,
                    due_on=variation.bill_on,
                    variation_id=variation.id,
                )
            )
            return
        left = -variation.amount
        for milestone in reversed(milestones):
            if left <= 0:
                break
            taken = min(left, milestone.amount)
            left -= taken
            if taken == milestone.amount:
                await self.session.delete(milestone)
            else:
                milestone.amount -= taken
        if left > Decimal(0):
            raise contract_error(ContractError.VALUE_TOO_LOW)

    async def _next_no(self, contract: Contract) -> int:
        statement = select(func.coalesce(func.max(ContractAmendment.amendment_no), 0)).where(
            ContractAmendment.organization_id == contract.organization_id,
            ContractAmendment.contract_id == contract.id,
        )
        return int(await self.session.scalar(statement) or 0) + 1

    async def _committed(self, variation: ContractVariation) -> ContractVariation:
        await self.session.commit()
        await self.session.refresh(variation)
        return variation
