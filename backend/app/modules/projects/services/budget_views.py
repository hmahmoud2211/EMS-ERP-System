"""Builds the read models of budgets (D-137), with a fixed number of queries."""

import uuid
from collections import defaultdict
from collections.abc import Sequence
from decimal import Decimal

from app.modules.approvals.interface import RecordApproval, current_approval
from app.modules.projects import permissions
from app.modules.projects.enums import BUDGET_OPEN, OVER, CostType, ProjectBudgetStatus
from app.modules.projects.models import PROJECT_BUDGET, Project, ProjectBudget, ProjectBudgetLine
from app.modules.projects.schemas.budgets import (
    CostTypeTotal,
    ProjectBudgetDetail,
    ProjectBudgetLineRead,
    ProjectBudgetRead,
    ProjectBudgetStanding,
)
from app.modules.projects.services.budget_access import BudgetDesk
from app.modules.projects.services.spending import spending_of
from app.shared.schemas.money import Money, money


class BudgetViews:
    def __init__(self, desk: BudgetDesk) -> None:
        self.desk = desk
        self.session = desk.session

    async def standing(self, project_id: uuid.UUID) -> ProjectBudgetStanding:
        project = await self.desk.project(project_id)
        reads = await self.revisions(project)
        approved = next((e for e in reads if e.status == ProjectBudgetStatus.APPROVED), None)
        spending = await spending_of(self.session, project)
        currency = spending.currency_code
        left = spending.left_of(approved.total.amount) if approved is not None else None
        return ProjectBudgetStanding(
            approved=approved,
            in_preparation=next((each for each in reads if each.status in BUDGET_OPEN), None),
            committed=money(spending.committed, currency),
            received=money(spending.received, currency),
            actual=Money(amount=spending.actual, currency=currency),
            remaining=money(left, currency),
            missing_rates=list(spending.missing_rates),
            can_manage=await self._may_manage(project),
        )

    async def revisions(self, project: Project) -> list[ProjectBudgetRead]:
        """The last one first."""
        budgets = await self.desk.budgets.all(
            ProjectBudget.project_id == project.id, order_by=(ProjectBudget.revision_no.desc(),)
        )
        lines = await self._lines(budgets)
        return [_read(each, lines[each.id]) for each in budgets]

    async def detail(self, project: Project, budget: ProjectBudget) -> ProjectBudgetDetail:
        lines = (await self._lines([budget]))[budget.id]
        state = await current_approval(
            self.session, budget.organization_id, PROJECT_BUDGET, budget.id
        )
        return ProjectBudgetDetail(
            **_read(budget, lines).model_dump(),
            project_number=project.number,
            project_name=project.name,
            lines=[
                ProjectBudgetLineRead(
                    id=each.id,
                    cost_type=CostType(each.cost_type),
                    description=each.description,
                    amount=Money(amount=each.amount, currency=budget.currency_code),
                )
                for each in lines
            ],
            approval=RecordApproval.model_validate(state) if state is not None else None,
            can_manage=await self._may_manage(project),
        )

    async def _may_manage(self, project: Project) -> bool:
        if project.status in OVER:
            return False
        return await self.desk.desk.may(permissions.BUDGETS_MANAGE, project.id)

    async def _lines(
        self, budgets: Sequence[ProjectBudget]
    ) -> dict[uuid.UUID, list[ProjectBudgetLine]]:
        lines = await self.desk.lines.all(
            ProjectBudgetLine.budget_id.in_([each.id for each in budgets]),
            order_by=(ProjectBudgetLine.position,),
        )
        grouped: dict[uuid.UUID, list[ProjectBudgetLine]] = defaultdict(list)
        for line in lines:
            grouped[line.budget_id].append(line)
        return grouped


def _read(budget: ProjectBudget, lines: Sequence[ProjectBudgetLine]) -> ProjectBudgetRead:
    sums: dict[str, Decimal] = defaultdict(Decimal)
    for line in lines:
        sums[line.cost_type] += line.amount
    currency = budget.currency_code
    return ProjectBudgetRead(
        id=budget.id,
        project_id=budget.project_id,
        revision_no=budget.revision_no,
        status=ProjectBudgetStatus(budget.status),
        reason=budget.reason,
        total=Money(amount=budget.total, currency=currency),
        by_type=[
            CostTypeTotal(cost_type=each, amount=Money(amount=sums[each], currency=currency))
            for each in CostType
            if each in sums
        ],
        submitted_at=budget.submitted_at,
        approved_at=budget.approved_at,
        version=budget.version,
        created_at=budget.created_at,
    )
