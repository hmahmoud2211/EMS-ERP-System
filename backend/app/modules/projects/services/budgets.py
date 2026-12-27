"""Preparing the budget of a project, and revising it (D-137, BUSINESS_WORKFLOWS A9). What was
approved never changes: another revision takes its place once that is approved."""

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime
from decimal import Decimal

from app.core.exceptions import FieldErrorCode
from app.modules.organizations.interface import Organization
from app.modules.projects import permissions
from app.modules.projects.enums import (
    BUDGET_EDITABLE,
    BUDGET_OPEN,
    ProjectBudgetStatus,
)
from app.modules.projects.exceptions import ProjectError, project_error
from app.modules.projects.models import Project, ProjectBudget, ProjectBudgetLine
from app.modules.projects.schemas.budgets import (
    ProjectBudgetCreate,
    ProjectBudgetLineInput,
    ProjectBudgetUpdate,
)
from app.modules.projects.services.access import check_not_over
from app.modules.projects.services.budget_access import BudgetDesk
from app.modules.projects.services.checks import invalid
from app.shared.services.records import apply


class BudgetService:
    def __init__(self, desk: BudgetDesk) -> None:
        self.desk = desk
        self.session = desk.session

    async def create(self, project_id: uuid.UUID, payload: ProjectBudgetCreate) -> ProjectBudget:
        """The first, or the next revision. The project is locked, so there is one at a time."""
        project = await self.desk.desk.to_change(project_id, permissions.BUDGETS_MANAGE)
        check_not_over(project)
        before = await self.desk.budgets.all(ProjectBudget.project_id == project.id)
        if any(each.status in BUDGET_OPEN for each in before):
            raise project_error(ProjectError.BUDGET_IN_PREPARATION)
        await self._check_reason(project, payload.reason)
        organization = await self.session.get_one(Organization, project.organization_id)
        budget = ProjectBudget(
            id=uuid.uuid7(),
            organization_id=project.organization_id,
            project_id=project.id,
            revision_no=max((each.revision_no for each in before), default=0) + 1,
            reason=payload.reason,
            currency_code=organization.base_currency_code,
            total=_total(payload.lines),
            status=ProjectBudgetStatus.DRAFT,
        )
        self.session.add(budget)
        await self.session.flush()
        await self._write(budget, payload.lines)
        return await self.desk.committed(budget)

    async def update(self, budget_id: uuid.UUID, payload: ProjectBudgetUpdate) -> ProjectBudget:
        project, budget = await self.desk.to_change(budget_id, payload.version)
        if budget.status not in BUDGET_EDITABLE:
            raise project_error(ProjectError.BUDGET_LOCKED)
        if "reason" in payload.changes():
            await self._check_reason(project, payload.reason)
            budget.reason = payload.reason
        if payload.lines is not None:
            budget.total = _total(payload.lines)
            # Its version moves with its lines, also when they come to the same total.
            budget.updated_at = datetime.now(UTC)
            await self._write(budget, payload.lines)
        return await self.desk.committed(budget)

    async def delete(self, budget_id: uuid.UUID) -> None:
        """A draft that never went for approval, or was withdrawn."""
        _, budget = await self.desk.to_change(budget_id)
        if budget.status != ProjectBudgetStatus.DRAFT:
            raise project_error(ProjectError.BUDGET_LOCKED)
        await self.session.delete(budget)
        await self.session.commit()

    async def _check_reason(self, project: Project, reason: str | None) -> None:
        """Changing an approved budget says why."""
        if reason is None and await self.desk.budgets.any(
            ProjectBudget.project_id == project.id,
            ProjectBudget.status == ProjectBudgetStatus.APPROVED,
        ):
            raise invalid("reason", FieldErrorCode.REQUIRED)

    async def _write(self, budget: ProjectBudget, wanted: Sequence[ProjectBudgetLineInput]) -> None:
        """Changed in place, so that the audit trail shows only what changed."""
        lines = await self.desk.lines.all(
            ProjectBudgetLine.budget_id == budget.id, order_by=(ProjectBudgetLine.position,)
        )
        for line, new in zip(lines, wanted, strict=False):
            apply(line, new.model_dump())
        for surplus in lines[len(wanted) :]:
            await self.session.delete(surplus)
        for position, new in enumerate(wanted[len(lines) :], start=len(lines) + 1):
            self.session.add(
                ProjectBudgetLine(
                    id=uuid.uuid7(),
                    organization_id=budget.organization_id,
                    budget_id=budget.id,
                    position=position,
                    **new.model_dump(),
                )
            )


def _total(lines: Sequence[ProjectBudgetLineInput]) -> Decimal:
    return sum((each.amount for each in lines), Decimal(0))
