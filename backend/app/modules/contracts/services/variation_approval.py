"""Sending a variation for internal approval, and what its outcome does (D-089, D-130,
BUSINESS_WORKFLOWS G3).

The organization sets up a request type for variations, with its workflow, which may route by the
size of the change (`amount`, with its currency, whichever way it goes), the change itself, the
days it adds, and its margin. Neither whoever sends it nor the contract's owner approves it
(SoD-07). It goes with its cost estimate, and a reduction no larger than the value.
"""

import uuid
from datetime import UTC, datetime
from decimal import Decimal
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, ErrorCode
from app.modules.approvals import interface as approvals
from app.modules.contracts import permissions
from app.modules.contracts.enums import VARIATION as MACHINE
from app.modules.contracts.enums import VariationStatus
from app.modules.contracts.exceptions import ContractError, contract_error
from app.modules.contracts.models import VARIATION, Contract, ContractVariation
from app.modules.contracts.schemas.variations import VariationSubmit, VariationWithdraw
from app.modules.contracts.services.access import ContractDesk
from app.modules.contracts.services.approval import ACTIONS, margin_percent
from app.modules.contracts.services.checks import check_active
from app.shared.repositories.records import RecordRepository
from app.shared.services.approvables import (
    ApprovableType,
    ApprovalOutcome,
    ApprovalSubject,
    Fact,
    FactKind,
    Outcome,
)


class VariationApprovals:
    def __init__(self, desk: ContractDesk) -> None:
        self.desk = desk
        self.session = desk.session

    async def submit(
        self, contract_id: uuid.UUID, variation_id: uuid.UUID, payload: VariationSubmit
    ) -> ContractVariation:
        desk = self.desk
        contract, variation = await desk.variation_to_change(
            contract_id, variation_id, permissions.VARIATIONS_MANAGE, payload.version
        )
        check_active(contract)
        returned = variation.status == VariationStatus.RETURNED
        status = MACHINE.target("submit", variation.status)
        if variation.cost_estimate is None:
            raise contract_error(ContractError.ESTIMATE_MISSING)
        if contract.value + variation.amount < 0:
            raise contract_error(ContractError.VALUE_TOO_LOW)
        workflow_id = None
        if returned:
            state = await self._state(variation)
            requester, request_type_id = state.requester_user_id, state.request_type_id
        else:
            chosen = await approvals.chosen_type(
                self.session, desk.registry, desk.caller, VARIATION, payload.request_type_id
            )
            if chosen is None:
                raise contract_error(ContractError.APPROVAL_UNAVAILABLE)
            requester, request_type_id = desk.user_id, chosen.id
            workflow_id = chosen.workflow_definition_id
        subject = variation_subject(contract, variation, requester, request_type_id)
        variation.status = status
        variation.submitted_at = datetime.now(UTC)
        await self.session.flush()  # Before the engine, whose outcome may already move it on.
        if workflow_id is None:
            await approvals.resubmit(self.session, desk.registry, subject, desk.user_id)
        else:
            await approvals.submit(self.session, desk.registry, subject, workflow_id)
        return await self._committed(variation)

    async def withdraw(
        self, contract_id: uuid.UUID, variation_id: uuid.UUID, payload: VariationWithdraw
    ) -> ContractVariation:
        """Once returned, or in review where its workflow allows it: a draft again."""
        desk = self.desk
        contract, variation = await desk.variation_to_change(
            contract_id, variation_id, permissions.VARIATIONS_MANAGE, payload.version
        )
        MACHINE.target("withdraw", variation.status)
        state = await self._state(variation)
        subject = variation_subject(
            contract, variation, state.requester_user_id, state.request_type_id
        )
        await approvals.cancel(self.session, desk.registry, subject, desk.user_id, payload.comment)
        return await self._committed(variation)

    async def _state(self, variation: ContractVariation) -> approvals.ApprovalState:
        state = await approvals.current_approval(
            self.session, variation.organization_id, VARIATION, variation.id
        )
        if state is None:
            raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
        return state

    async def _committed(self, variation: ContractVariation) -> ContractVariation:
        await self.session.commit()
        await self.session.refresh(variation)
        return variation


def variation_subject(
    contract: Contract,
    variation: ContractVariation,
    requester: uuid.UUID,
    request_type_id: uuid.UUID | None,
) -> ApprovalSubject:
    """The variation as approvers see it, and as the workflow routes it."""
    owner = contract.owner_user_id
    return ApprovalSubject(
        entity_type=VARIATION,
        entity_id=variation.id,
        organization_id=variation.organization_id,
        requester_user_id=requester,
        reference=f"{contract.number} V{variation.variation_no}",
        prepared_by_user_id=owner if owner != requester else None,
        amount=abs(variation.amount),
        currency_code=contract.currency_code,
        facts={
            "change": variation.amount,
            "extension_days": Decimal(variation.extension_days),
            "margin_percent": margin_percent(variation.amount, variation.cost_estimate),
        },
        request_type_id=request_type_id,
    )


async def apply_outcome(session: AsyncSession, outcome: ApprovalOutcome) -> None:
    """Moves the variation to its approval's outcome. `submit` moved it into review."""
    action = ACTIONS.get(outcome.outcome)
    if action is None:
        return
    variations = RecordRepository(session, ContractVariation, outcome.organization_id)
    variation = await variations.get(outcome.entity_id, lock=True)
    if variation is None:
        msg = "An approval outlived its variation"
        raise LookupError(msg)
    variation.status = MACHINE.target(action, variation.status)
    if outcome.outcome is Outcome.APPROVED:
        variation.approved_at = datetime.now(UTC)


APPROVABLE_VARIATION: Final = ApprovableType(
    VARIATION,
    hook=apply_outcome,
    facts=(
        Fact("change", FactKind.DECIMAL),
        Fact("extension_days", FactKind.DECIMAL),
        Fact("margin_percent", FactKind.DECIMAL),
    ),
    link="/contract-variations/{id}",
)
