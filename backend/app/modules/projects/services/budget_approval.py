"""Sending a budget for approval, and what its outcome does (D-089, D-137, BUSINESS_WORKFLOWS A9).

The organization sets up a request type for project budgets, with its workflow. A workflow may route
by the total (`amount`, with its currency), by how much the budget changes, and by whether it is a
revision of an approved one. No amount comes with the system: the owner sets them. Neither whoever
sends it nor whoever wrote it approves it (SoD-01).
"""

import uuid
from datetime import UTC, datetime
from decimal import Decimal
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, ErrorCode
from app.modules.approvals import interface as approvals
from app.modules.projects.enums import BUDGET as MACHINE
from app.modules.projects.enums import ProjectBudgetStatus
from app.modules.projects.exceptions import ProjectError, project_error
from app.modules.projects.models import PROJECT_BUDGET, Project, ProjectBudget
from app.modules.projects.schemas.budgets import ProjectBudgetSubmit, ProjectBudgetWithdraw
from app.modules.projects.services.budget_access import BudgetDesk
from app.shared.repositories.records import RecordRepository
from app.shared.services.approvables import (
    ApprovableType,
    ApprovalOutcome,
    ApprovalSubject,
    Fact,
    FactKind,
    Outcome,
)

_ACTIONS: Final = {
    Outcome.APPROVED: "approve",
    Outcome.REJECTED: "reject",
    Outcome.RETURNED: "return",
    Outcome.CANCELLED: "withdraw",
}


class BudgetApprovals:
    def __init__(self, desk: BudgetDesk) -> None:
        self.desk = desk
        self.session = desk.session
        self.registry = desk.desk.registry
        self.user_id = desk.desk.user_id

    async def submit(self, budget_id: uuid.UUID, payload: ProjectBudgetSubmit) -> ProjectBudget:
        """A draft starts an approval. A returned one goes back into its own, under the same
        workflow version and for the same requester."""
        project, budget = await self.desk.to_change(budget_id, payload.version)
        returned = budget.status == ProjectBudgetStatus.RETURNED
        status = MACHINE.target("submit", budget.status)
        workflow_id = None
        if returned:
            state = await self._state(budget)
            requester, request_type_id = state.requester_user_id, state.request_type_id
        else:
            chosen = await approvals.chosen_type(
                self.session,
                self.registry,
                self.desk.desk.caller,
                PROJECT_BUDGET,
                payload.request_type_id,
            )
            if chosen is None:
                raise project_error(ProjectError.BUDGET_APPROVAL_UNAVAILABLE)
            requester, request_type_id = self.user_id, chosen.id
            workflow_id = chosen.workflow_definition_id
        subject = await self._subject(project, budget, requester, request_type_id)
        budget.status, budget.submitted_at = status, datetime.now(UTC)
        await self.session.flush()  # Before the engine, whose outcome may already move it on.
        if workflow_id is None:
            await approvals.resubmit(self.session, self.registry, subject, self.user_id)
        else:
            await approvals.submit(self.session, self.registry, subject, workflow_id)
        return await self.desk.committed(budget)

    async def withdraw(self, budget_id: uuid.UUID, payload: ProjectBudgetWithdraw) -> ProjectBudget:
        """Once returned, or in review where its workflow allows it: a draft again."""
        project, budget = await self.desk.to_change(budget_id, payload.version)
        MACHINE.target("withdraw", budget.status)
        state = await self._state(budget)
        subject = await self._subject(
            project, budget, state.requester_user_id, state.request_type_id
        )
        await approvals.cancel(self.session, self.registry, subject, self.user_id, payload.comment)
        return await self.desk.committed(budget)

    async def _state(self, budget: ProjectBudget) -> approvals.ApprovalState:
        state = await approvals.current_approval(
            self.session, budget.organization_id, PROJECT_BUDGET, budget.id
        )
        if state is None:
            raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
        return state

    async def _subject(
        self,
        project: Project,
        budget: ProjectBudget,
        requester: uuid.UUID,
        request_type_id: uuid.UUID | None,
    ) -> ApprovalSubject:
        """The budget as approvers see it, and as the workflow routes it."""
        approved = await approved_budget(self.session, project)
        written_by = budget.created_by_id
        return ApprovalSubject(
            entity_type=PROJECT_BUDGET,
            entity_id=budget.id,
            organization_id=budget.organization_id,
            requester_user_id=requester,
            reference=f"{project.number} B{budget.revision_no}",
            prepared_by_user_id=written_by if written_by != requester else None,
            amount=budget.total,
            currency_code=budget.currency_code,
            facts={
                "change": budget.total - (approved.total if approved else Decimal(0)),
                "is_revision": approved is not None,
            },
            request_type_id=request_type_id,
        )


async def approved_budget(session: AsyncSession, project: Project) -> ProjectBudget | None:
    """The one that stands."""
    return await RecordRepository(session, ProjectBudget, project.organization_id).one(
        ProjectBudget.project_id == project.id,
        ProjectBudget.status == ProjectBudgetStatus.APPROVED,
    )


async def apply_outcome(session: AsyncSession, outcome: ApprovalOutcome) -> None:
    """Moves the budget to its approval's outcome. Once approved, it takes the place of the one
    before it in the same transaction."""
    action = _ACTIONS.get(outcome.outcome)
    if action is None:
        return
    budgets = RecordRepository(session, ProjectBudget, outcome.organization_id)
    budget = await budgets.get(outcome.entity_id, lock=True)
    if budget is None:
        msg = "An approval outlived its budget"
        raise LookupError(msg)
    status = MACHINE.target(action, budget.status)
    if outcome.outcome is Outcome.APPROVED:
        before = await budgets.one(
            ProjectBudget.project_id == budget.project_id,
            ProjectBudget.status == ProjectBudgetStatus.APPROVED,
            lock=True,
        )
        if before is not None:
            before.status = MACHINE.target("supersede", before.status)
            await session.flush()  # One stands at a time.
        budget.approved_at = datetime.now(UTC)
    budget.status = status


APPROVABLE_BUDGET: Final = ApprovableType(
    PROJECT_BUDGET,
    hook=apply_outcome,
    facts=(Fact("change", FactKind.DECIMAL), Fact("is_revision", FactKind.BOOLEAN)),
    link="/projects/budgets/{id}",
)
