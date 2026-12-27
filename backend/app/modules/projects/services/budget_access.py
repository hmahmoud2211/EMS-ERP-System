"""Who sees and changes the budgets of which projects (D-137). Seeing one needs
`projects.budgets.view` over its project. Its approvers read it while they decide, without any
permission of the module."""

import uuid

from app.core.exceptions import AppError, ErrorCode
from app.modules.approvals.interface import lock_approval, reviews
from app.modules.projects import permissions
from app.modules.projects.models import PROJECT_BUDGET, Project, ProjectBudget, ProjectBudgetLine
from app.modules.projects.services.access import ProjectDesk, check_not_over
from app.shared.repositories.records import RecordRepository
from app.shared.services.records import found
from app.shared.services.versioning import ensure_version


class BudgetDesk:
    def __init__(self, desk: ProjectDesk) -> None:
        self.desk = desk
        self.session = desk.session
        self.organization_id = desk.organization_id
        self.budgets = RecordRepository(desk.session, ProjectBudget, desk.organization_id)
        self.lines = RecordRepository(desk.session, ProjectBudgetLine, desk.organization_id)

    async def project(self, project_id: uuid.UUID) -> Project:
        """Whose budget the caller may see."""
        project = await self.desk.to_read(project_id)
        if not await self.desk.may(permissions.BUDGETS_VIEW, project.id):
            raise AppError(ErrorCode.PERMISSION_DENIED)
        return project

    async def to_read(self, budget_id: uuid.UUID) -> tuple[Project, ProjectBudget]:
        budget = found(await self.budgets.get(budget_id))
        if await reviews(
            self.session, self.organization_id, self.desk.user_id, PROJECT_BUDGET, budget.id
        ):
            return found(await self.desk.projects.get(budget.project_id)), budget
        return await self.project(budget.project_id), budget

    async def to_change(
        self, budget_id: uuid.UUID, version: int | None = None
    ) -> tuple[Project, ProjectBudget]:
        """Its project, then its approval, then the budget: locked in the order the engine takes
        them, and still at the version the caller read."""
        budget = found(await self.budgets.get(budget_id))
        project = await self.desk.to_change(budget.project_id, permissions.BUDGETS_MANAGE)
        await lock_approval(self.session, self.organization_id, PROJECT_BUDGET, budget_id)
        budget = found(await self.budgets.get(budget_id, lock=True))
        if version is not None:
            ensure_version(budget.version, version)
        check_not_over(project)
        return project, budget

    async def committed(self, budget: ProjectBudget) -> ProjectBudget:
        await self.session.commit()
        await self.session.refresh(budget)
        return budget
