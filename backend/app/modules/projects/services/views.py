"""Builds the read models of projects, with a fixed number of queries per page (D-135). The
contract's value is left out, not sent as null, where `projects.costs.view` doesn't reach."""

from collections.abc import Collection

from app.modules.contracts.interface import contracts_of
from app.modules.crm.interface import parties
from app.modules.organizations.interface import (
    Branch,
    BranchSummary,
    Department,
    DepartmentSummary,
    find_all,
)
from app.modules.projects import permissions
from app.modules.projects.enums import OVER, UNFINISHED, ProjectPriority, ProjectStatus
from app.modules.projects.models import Project, ProjectCategory
from app.modules.projects.repositories.planning import tasks_done
from app.modules.projects.schemas.categories import ProjectCategorySummary
from app.modules.projects.schemas.projects import (
    COST_FIELDS,
    ProjectContract,
    ProjectListItem,
    ProjectRead,
)
from app.modules.projects.services.access import ProjectDesk
from app.modules.projects.services.checks import today
from app.modules.projects.services.members import member_count
from app.modules.projects.services.projects import deletable
from app.modules.users.interface import user_summaries
from app.shared.repositories.records import RecordRepository
from app.shared.schemas.money import Money
from app.shared.services.masking import without


class ProjectViews:
    def __init__(self, desk: ProjectDesk) -> None:
        self.desk = desk
        self.session = desk.session

    async def list_items(self, projects: Collection[Project]) -> list[ProjectListItem]:
        desk = self.desk
        named = await parties(
            self.session,
            desk.registry,
            desk.caller,
            customers=(each.customer_id for each in projects),
        )
        managers = await user_summaries(self.session, {each.manager_user_id for each in projects})
        categories = await RecordRepository(
            self.session, ProjectCategory, desk.organization_id
        ).among({each.category_id for each in projects})
        done = await tasks_done(self.session, desk.organization_id, {each.id for each in projects})
        return [
            ProjectListItem(
                id=project.id,
                number=project.number,
                name=project.name,
                status=ProjectStatus(project.status),
                priority=ProjectPriority(project.priority),
                completion_percent=_percent(project, *done.get(project.id, (0, 0))),
                customer=named.customers.get(project.customer_id),
                category=ProjectCategorySummary.model_validate(categories[project.category_id]),
                manager=managers.get(project.manager_user_id),
                starts_on=project.starts_on,
                due_on=project.due_on,
                overdue=_overdue(project),
                version=project.version,
                created_at=project.created_at,
                updated_at=project.updated_at,
            )
            for project in projects
        ]

    async def read(self, project: Project) -> ProjectRead:
        desk, organization_id = self.desk, self.desk.organization_id
        [item] = await self.list_items([project])
        contract_ids = {project.contract_id} if project.contract_id is not None else set()
        contracts = await contracts_of(self.session, organization_id, contract_ids)
        contract = next(iter(contracts.values()), None)
        departments = await find_all(
            self.session, organization_id, Department, {project.department_id}
        )
        branch_ids = {project.branch_id} if project.branch_id is not None else set()
        branches = await find_all(self.session, organization_id, Branch, branch_ids)
        branch = next(iter(branches.values()), None)
        is_open = project.status not in OVER
        costs = await desk.may(permissions.COSTS_VIEW, project.id)
        read = ProjectRead(
            **item.model_dump(),
            description=project.description,
            contract=ProjectContract(id=contract.id, number=contract.number, title=contract.title)
            if contract
            else None,
            department=DepartmentSummary.model_validate(departments[project.department_id]),
            branch=BranchSummary.model_validate(branch) if branch is not None else None,
            location=project.location,
            started_on=project.started_on,
            completed_on=project.completed_on,
            closed_on=project.closed_on,
            cancelled_on=project.cancelled_on,
            status_reason=project.status_reason,
            member_count=await member_count(desk, project.id),
            contract_value=Money(amount=contract.value, currency=contract.currency_code)
            if contract
            else None,
            can_update=is_open and await desk.may(permissions.UPDATE, project.id),
            can_delete=await self._deletable(project),
            can_manage_members=is_open and await desk.may(permissions.MEMBERS_MANAGE, project.id),
            can_plan=is_open and await desk.may(permissions.TASKS_MANAGE, project.id),
            can_see_budget=await desk.may(permissions.BUDGETS_VIEW, project.id),
            can_see_costs=costs,
        )
        return read if costs else without(read, COST_FIELDS)

    async def _deletable(self, project: Project) -> bool:
        if not await self.desk.may(permissions.DELETE, project.id):
            return False
        return await deletable(self.session, project)


def _percent(project: Project, done: int, counted: int) -> int:
    """Rounded down, so it is 100 only when everything is done. A completed project is whole."""
    if project.completed_on is not None:
        return 100
    return done * 100 // counted if counted else 0


def _overdue(project: Project) -> bool:
    return project.status in UNFINISHED and project.due_on is not None and project.due_on < today()
