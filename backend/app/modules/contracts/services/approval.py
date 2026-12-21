"""Sending a contract for approval, and what its outcome does (D-089, D-130, BUSINESS_WORKFLOWS A6).

The organization sets up a request type for contracts, with its workflow. A workflow may route by
the value before tax (`amount`, with its currency), the margin, the advance, and the retention.
Neither whoever sends it nor its owner approves it (SoD-07). An approved contract changes only
through accepted variations.
"""

import uuid
from datetime import UTC, datetime
from decimal import Decimal
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.approvals import interface as approvals
from app.modules.contracts import permissions
from app.modules.contracts.enums import CONTRACT as MACHINE
from app.modules.contracts.enums import ContractStatus
from app.modules.contracts.exceptions import ContractError, contract_error
from app.modules.contracts.models import CONTRACT, Contract
from app.modules.contracts.schemas.contracts import ContractSubmit, ContractWithdraw
from app.modules.contracts.services.access import ContractDesk
from app.modules.contracts.services.checks import invalid
from app.modules.contracts.services.milestones import Milestones
from app.shared.repositories.records import RecordRepository
from app.shared.services.approvables import (
    ApprovableType,
    ApprovalOutcome,
    ApprovalSubject,
    Fact,
    FactKind,
    Outcome,
)
from app.shared.services.rounding import HUNDRED, rounded

ACTIONS: Final = {
    Outcome.APPROVED: "approve",
    Outcome.REJECTED: "reject",
    Outcome.RETURNED: "return",
    Outcome.CANCELLED: "withdraw",
}


class ContractApprovals:
    def __init__(self, desk: ContractDesk) -> None:
        self.desk = desk
        self.session = desk.session

    async def submit(self, contract_id: uuid.UUID, payload: ContractSubmit) -> Contract:
        """A draft starts an approval. A returned one goes back into its own, under the same
        workflow version and for the same requester."""
        desk = self.desk
        contract = await desk.to_change(contract_id, permissions.UPDATE, payload.version)
        returned = contract.status == ContractStatus.RETURNED
        status = MACHINE.target("submit", contract.status)
        await self._check_ready(contract)
        workflow_id = None
        if returned:
            state = await self._state(contract)
            requester, request_type_id = state.requester_user_id, state.request_type_id
        else:
            chosen = await approvals.chosen_type(
                self.session, desk.registry, desk.caller, CONTRACT, payload.request_type_id
            )
            if chosen is None:
                raise contract_error(ContractError.APPROVAL_UNAVAILABLE)
            requester, request_type_id = desk.user_id, chosen.id
            workflow_id = chosen.workflow_definition_id
        subject = contract_subject(contract, requester, request_type_id)
        contract.status = status
        await self.session.flush()  # Before the engine, whose outcome may already move it on.
        if workflow_id is None:
            await approvals.resubmit(self.session, desk.registry, subject, desk.user_id)
        else:
            await approvals.submit(self.session, desk.registry, subject, workflow_id)
        return await self._committed(contract)

    async def withdraw(self, contract_id: uuid.UUID, payload: ContractWithdraw) -> Contract:
        """Once returned, or in review where its workflow allows it: a draft again."""
        desk = self.desk
        contract = await desk.to_change(contract_id, permissions.UPDATE, payload.version)
        MACHINE.target("withdraw", contract.status)
        state = await self._state(contract)
        subject = contract_subject(contract, state.requester_user_id, state.request_type_id)
        await approvals.cancel(self.session, desk.registry, subject, desk.user_id, payload.comment)
        return await self._committed(contract)

    async def _check_ready(self, contract: Contract) -> None:
        """Its dates, and milestones that come to its value."""
        for field in ("starts_on", "ends_on"):
            if getattr(contract, field) is None:
                raise invalid(field, FieldErrorCode.REQUIRED)
        total = await Milestones(self.desk).total(contract)
        if contract.value <= 0 or total != contract.value:
            raise contract_error(ContractError.MILESTONES_UNBALANCED)

    async def _state(self, contract: Contract) -> approvals.ApprovalState:
        state = await approvals.current_approval(
            self.session, contract.organization_id, CONTRACT, contract.id
        )
        if state is None:
            raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
        return state

    async def _committed(self, contract: Contract) -> Contract:
        await self.session.commit()
        await self.session.refresh(contract)
        return contract


def margin_percent(value: Decimal, cost: Decimal | None) -> Decimal | None:
    if cost is None or value <= 0:
        return None
    return rounded((value - cost) * HUNDRED / value, 2)


def contract_subject(
    contract: Contract, requester: uuid.UUID, request_type_id: uuid.UUID | None
) -> ApprovalSubject:
    """The contract as approvers see it, and as the workflow routes it."""
    owner = contract.owner_user_id
    return ApprovalSubject(
        entity_type=CONTRACT,
        entity_id=contract.id,
        organization_id=contract.organization_id,
        requester_user_id=requester,
        reference=contract.number,
        prepared_by_user_id=owner if owner != requester else None,
        amount=contract.value,
        currency_code=contract.currency_code,
        facts={
            "margin_percent": margin_percent(contract.value, contract.expected_cost),
            "advance_percent": contract.advance_percent,
            "retention_percent": contract.retention_percent,
        },
        request_type_id=request_type_id,
    )


async def apply_outcome(session: AsyncSession, outcome: ApprovalOutcome) -> None:
    """Moves the contract to its approval's outcome. `submit` moved it into review."""
    action = ACTIONS.get(outcome.outcome)
    if action is None:
        return
    contracts = RecordRepository(session, Contract, outcome.organization_id)
    contract = await contracts.get(outcome.entity_id, lock=True)
    if contract is None:
        msg = "An approval outlived its contract"
        raise LookupError(msg)
    contract.status = MACHINE.target(action, contract.status)
    if outcome.outcome is Outcome.APPROVED:
        contract.approved_at = datetime.now(UTC)


APPROVABLE_CONTRACT: Final = ApprovableType(
    CONTRACT,
    hook=apply_outcome,
    facts=(
        Fact("margin_percent", FactKind.DECIMAL),
        Fact("advance_percent", FactKind.DECIMAL),
        Fact("retention_percent", FactKind.DECIMAL),
    ),
    link="/contracts/{id}",
)
