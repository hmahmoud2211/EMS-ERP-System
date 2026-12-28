"""Budgets: `/projects/{id}/budget`, how it stands, `/projects/{id}/budgets`, its revisions, and
`/project-budgets/{id}`, one of them, which its approvers open too (D-137, BUSINESS_WORKFLOWS A9).

    draft -submit-> in_review -(its workflow)-> approved, rejected, or returned
    returned -submit-> in_review; in_review or returned -withdraw-> draft
    approved -(the next one is approved)-> superseded
"""

import uuid
from typing import Final

from fastapi import APIRouter, status

from app.modules.projects.models import ProjectBudget
from app.modules.projects.routers.common import (
    CONFLICT_RESPONSES,
    ITEM,
    TAGS,
    BudgetsDesk,
    BudgetsViewDesk,
    ReadDesk,
)
from app.modules.projects.schemas.budgets import (
    ProjectBudgetCreate,
    ProjectBudgetDetail,
    ProjectBudgetRead,
    ProjectBudgetStanding,
    ProjectBudgetSubmit,
    ProjectBudgetUpdate,
    ProjectBudgetWithdraw,
)
from app.modules.projects.services.access import ProjectDesk
from app.modules.projects.services.budget_access import BudgetDesk
from app.modules.projects.services.budget_approval import BudgetApprovals
from app.modules.projects.services.budget_views import BudgetViews
from app.modules.projects.services.budgets import BudgetService

router = APIRouter(tags=TAGS)
BUDGET: Final = "/project-budgets/{budget_id}"


async def _detail(desk: ProjectDesk, budget: ProjectBudget) -> ProjectBudgetDetail:
    budgets = BudgetDesk(desk)
    return await BudgetViews(budgets).detail(await desk.to_read(budget.project_id), budget)


@router.get(f"{ITEM}/budget", name="projects_get_budget")
async def get_budget(project_id: uuid.UUID, desk: BudgetsViewDesk) -> ProjectBudgetStanding:
    """The approved budget against what was committed, received, and posted."""
    return await BudgetViews(BudgetDesk(desk)).standing(project_id)


@router.get(f"{ITEM}/budgets", name="projects_list_budgets")
async def list_budgets(project_id: uuid.UUID, desk: BudgetsViewDesk) -> list[ProjectBudgetRead]:
    """Its revisions, the last one first."""
    budgets = BudgetDesk(desk)
    return await BudgetViews(budgets).revisions(await budgets.project(project_id))


@router.post(
    f"{ITEM}/budgets",
    name="projects_create_budget",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_budget(
    project_id: uuid.UUID, payload: ProjectBudgetCreate, desk: BudgetsDesk
) -> ProjectBudgetDetail:
    """A draft, one at a time (`409 projects.budget_in_preparation`)."""
    return await _detail(desk, await BudgetService(BudgetDesk(desk)).create(project_id, payload))


@router.get(BUDGET, name="projects_get_budget_revision")
async def get_budget_revision(budget_id: uuid.UUID, desk: ReadDesk) -> ProjectBudgetDetail:
    """Also for its approvers, while they decide."""
    budgets = BudgetDesk(desk)
    return await BudgetViews(budgets).detail(*await budgets.to_read(budget_id))


@router.patch(BUDGET, name="projects_update_budget", responses=CONFLICT_RESPONSES)
async def update_budget(
    budget_id: uuid.UUID, payload: ProjectBudgetUpdate, desk: BudgetsDesk
) -> ProjectBudgetDetail:
    """While it is a draft or returned (`409 projects.budget_locked`)."""
    return await _detail(desk, await BudgetService(BudgetDesk(desk)).update(budget_id, payload))


@router.delete(
    BUDGET,
    name="projects_delete_budget",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_budget(budget_id: uuid.UUID, desk: BudgetsDesk) -> None:
    """A draft."""
    await BudgetService(BudgetDesk(desk)).delete(budget_id)


@router.post(
    f"{BUDGET}/actions/submit", name="projects_submit_budget", responses=CONFLICT_RESPONSES
)
async def submit_budget(
    budget_id: uuid.UUID, payload: ProjectBudgetSubmit, desk: BudgetsDesk
) -> ProjectBudgetDetail:
    """For approval, through the organization's workflow for project budgets. Neither whoever
    sends it nor whoever wrote it approves it."""
    return await _detail(desk, await BudgetApprovals(BudgetDesk(desk)).submit(budget_id, payload))


@router.post(
    f"{BUDGET}/actions/withdraw", name="projects_withdraw_budget", responses=CONFLICT_RESPONSES
)
async def withdraw_budget(
    budget_id: uuid.UUID, payload: ProjectBudgetWithdraw, desk: BudgetsDesk
) -> ProjectBudgetDetail:
    """Out of its approval: a draft again."""
    return await _detail(desk, await BudgetApprovals(BudgetDesk(desk)).withdraw(budget_id, payload))
