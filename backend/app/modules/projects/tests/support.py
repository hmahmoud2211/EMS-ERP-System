"""Test support for projects: the sales office's signed contracts, with projects made directly
(D-135).

A project made here is as the services would leave it, so a test of one endpoint doesn't depend on
others. Everything is synthetic.
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import Any, Final

import httpx
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.approvals.tests.requests import request_type
from app.modules.approvals.tests.support import Person, published_workflow, user_step
from app.modules.contracts.tests.support import MODULES as CONTRACT_MODULES
from app.modules.contracts.tests.support import Contracting
from app.modules.crm.tests.support import SalesOffice
from app.modules.finance.interface import SourceRef, keep_analytic_account
from app.modules.projects.enums import ProjectStatus
from app.modules.projects.models import (
    PROJECT,
    PROJECT_BUDGET,
    Project,
    ProjectBudget,
    ProjectBudgetLine,
    ProjectCategory,
    ProjectMember,
    ProjectMilestone,
    ProjectTask,
    TaskAssignee,
    TaskDependency,
    WbsElement,
)
from app.modules.projects.permissions import MODULE_FLAG, PERMISSIONS
from app.shared.models.base import Base
from app.shared.registries import ModuleRegistry
from app.shared.services.configuration import FeatureFlagDefinition
from app.shared.services.scope import Reach
from tests.support.access import Caller

MODULES: Final = (*CONTRACT_MODULES, "projects")
ALL_PERMISSIONS: Final = tuple(definition.code for definition in PERMISSIONS)
PROJECTS: Final = "/api/v1/projects"
TASKS: Final = "/api/v1/project-tasks"
BUDGETS: Final = "/api/v1/project-budgets"
CATEGORIES: Final = "/api/v1/project-categories"

_STARTED: Final = frozenset({"active", "on_hold", "completed", "closed"})
_COMPLETED: Final = frozenset({"completed", "closed"})
_STOPPED: Final = frozenset({"on_hold", "cancelled"})


def switched_on(registry: ModuleRegistry) -> None:
    """The module, which is off by default until its phase is signed off."""
    registry.feature_flags[MODULE_FLAG.key] = FeatureFlagDefinition(MODULE_FLAG.key, default=True)


def today() -> date:
    return datetime.now(UTC).date()


def works_on(person: Person, *project_ids: uuid.UUID) -> Reach:
    """What a grant at the `project` scope covers."""
    return Reach(user_ids=frozenset({person.user_id}), project_ids=frozenset(project_ids))


@dataclass
class Delivery:
    """The organization's projects, with its contracts."""

    contracting: Contracting

    @property
    def office(self) -> SalesOffice:
        return self.contracting.office

    @property
    def session(self) -> AsyncSession:
        return self.contracting.session

    @property
    def organization_id(self) -> uuid.UUID:
        return self.office.organization_id

    @property
    def department_id(self) -> uuid.UUID:
        """Limited to `branch_id`."""
        return self.office.staff.records.department_id

    @property
    def branch_id(self) -> uuid.UUID:
        return self.office.staff.records.branch_id

    async def person(self, **options: Any) -> Person:
        return await self.contracting.person(**options)

    def caller(self, person: Person, *codes: str, **options: Any) -> Caller:
        return self.contracting.caller(person, *codes, **options)

    async def signed(self, owner: Person, **values: Any) -> uuid.UUID:
        """An active contract worth 1000.00 EGP."""
        return await self.contracting.contract(owner, "active", **values)

    async def category(self, **values: Any) -> uuid.UUID:
        code = f"SYN-{uuid.uuid7().hex[-8:].upper()}"
        defaults = {"code": code, "name_en": f"Synthetic type {code}"}
        return await self.office.add(ProjectCategory(**self.office.ids(), **(defaults | values)))

    async def body(self, contract_id: uuid.UUID, **values: Any) -> dict[str, Any]:
        """What starts a project from the contract."""
        required = {
            "contract_id": contract_id,
            "category_id": await self.category(),
            "department_id": self.department_id,
        }
        return {name: str(value) for name, value in required.items()} | values

    async def project(
        self,
        manager: Person,
        status: str = ProjectStatus.PLANNING,
        *,
        contract_owner: Person | None = None,
        **values: Any,
    ) -> uuid.UUID:
        """From a new signed contract, of the manager's unless said otherwise, due in a year, with
        the days its status needs. `contract_id=None` makes one without a contract."""
        if "contract_id" not in values:
            contract_id = await self.signed(contract_owner or manager)
            contract = await self.contracting.reload(contract_id)
            values |= {"contract_id": contract_id, "customer_id": contract.customer_id}
        ids = self.office.ids()
        number = f"PRJ-TEST-{uuid.uuid7().hex[-8:].upper()}"
        defaults: dict[str, Any] = {
            "number": number,
            "name": "Synthetic BMS project",
            "category_id": await self.category(),
            "department_id": self.department_id,
            "branch_id": self.branch_id,
            "starts_on": today() - timedelta(days=10),
            "due_on": today() + timedelta(days=365),
            "started_on": today() - timedelta(days=5) if status in _STARTED else None,
            "completed_on": today() - timedelta(days=1) if status in _COMPLETED else None,
            "closed_on": today() if status == ProjectStatus.CLOSED else None,
            "cancelled_on": today() if status == ProjectStatus.CANCELLED else None,
            "status_reason": "Synthetic reason" if status in _STOPPED else None,
        }
        account_id = await keep_analytic_account(
            self.session,
            self.organization_id,
            SourceRef(PROJECT, ids["id"]),
            code=number,
            name_en="Synthetic BMS project",
            name_ar=None,
            is_active=True,
        )
        return await self.office.add(
            Project(
                **ids,
                manager_user_id=manager.user_id,
                status=status,
                analytic_account_id=account_id,
                **(defaults | values),
            )
        )

    async def member(self, project_id: uuid.UUID, person: Person) -> uuid.UUID:
        return await self.office.add(
            ProjectMember(
                **self.office.ids(), project_id=project_id, employee_id=person.employee_id
            )
        )

    async def element(self, project_id: uuid.UUID, **values: Any) -> uuid.UUID:
        defaults: dict[str, Any] = {"name": "Synthetic part", "position": 1}
        return await self.office.add(
            WbsElement(**self.office.ids(), project_id=project_id, **(defaults | values))
        )

    async def task(
        self,
        project_id: uuid.UUID,
        status: str = "todo",
        *,
        given_to: tuple[Person, ...] = (),
        after: tuple[uuid.UUID, ...] = (),
        **values: Any,
    ) -> uuid.UUID:
        """With the days its status needs, given to these people once they have finished `after`."""
        started = status in {"in_progress", "blocked", "done"}
        defaults: dict[str, Any] = {
            "task_no": await self._next_task_no(project_id),
            "title": "Synthetic task",
            "started_on": today() - timedelta(days=2) if started else None,
            "completed_on": today() if status == "done" else None,
            "status_reason": "Synthetic reason" if status in {"blocked", "cancelled"} else None,
        }
        task_id = await self.office.add(
            ProjectTask(
                **self.office.ids(), project_id=project_id, status=status, **(defaults | values)
            )
        )
        for person in given_to:
            ids = self.office.ids()
            await self.office.add(
                TaskAssignee(**ids, task_id=task_id, employee_id=person.employee_id)
            )
        for other_id in after:
            await self.office.add(
                TaskDependency(**self.office.ids(), task_id=task_id, depends_on_id=other_id)
            )
        return task_id

    async def _next_task_no(self, project_id: uuid.UUID) -> int:
        highest = select(func.max(ProjectTask.task_no)).where(ProjectTask.project_id == project_id)
        return (await self.session.scalar(highest) or 0) + 1

    async def milestone(self, project_id: uuid.UUID, **values: Any) -> uuid.UUID:
        defaults: dict[str, Any] = {
            "name": "Synthetic milestone",
            "due_on": today() + timedelta(days=30),
        }
        return await self.office.add(
            ProjectMilestone(**self.office.ids(), project_id=project_id, **(defaults | values))
        )

    async def budget(
        self,
        project_id: uuid.UUID,
        status: str = "draft",
        amounts: tuple[tuple[str, str], ...] = (("material", "600.00"), ("labor", "400.00")),
        **values: Any,
    ) -> uuid.UUID:
        """A revision, with a line for each cost type and amount."""
        now = datetime.now(UTC)
        ids = self.office.ids()
        defaults: dict[str, Any] = {
            "revision_no": 1,
            "currency_code": "EGP",
            "total": sum(Decimal(amount) for _, amount in amounts),
            "submitted_at": None if status == "draft" else now,
            "approved_at": now if status in {"approved", "superseded"} else None,
        }
        await self.office.add(
            ProjectBudget(**ids, project_id=project_id, status=status, **(defaults | values))
        )
        for position, (cost_type, amount) in enumerate(amounts, start=1):
            await self.office.add(
                ProjectBudgetLine(
                    **self.office.ids(),
                    budget_id=ids["id"],
                    position=position,
                    cost_type=cost_type,
                    amount=Decimal(amount),
                )
            )
        return ids["id"]

    async def budgets_approved_by(self, *steps: Person | dict[str, Any]) -> None:
        """The organization's request type for project budgets: a step for each approver, or as
        written."""
        written = [
            user_step(order, each) if isinstance(each, Person) else each
            for order, each in enumerate(steps, start=1)
        ]
        workflow_id = await published_workflow(
            self.session, self.organization_id, written, entity_type=PROJECT_BUDGET
        )
        await request_type(
            self.session, self.organization_id, workflow_id, None, entity_type=PROJECT_BUDGET
        )
        await self.session.commit()

    async def reload(self, project_id: uuid.UUID) -> Project:
        statement = (
            select(Project)
            .where(Project.id == project_id)
            .execution_options(populate_existing=True)
        )
        return (await self.session.execute(statement)).scalar_one()

    async def account(self, project_id: uuid.UUID) -> tuple[str, str, bool]:
        """What the ledger knows the project by: its code, name, and whether it is in use."""
        accounts = Base.metadata.tables["analytic_accounts"].c
        statement = select(accounts.code, accounts.name_en, accounts.status).where(
            accounts.source_type == PROJECT, accounts.source_id == project_id
        )
        code, name, status = (await self.session.execute(statement)).one()
        return code, name, status == "active"


async def act(
    client: httpx.AsyncClient,
    delivery: Delivery,
    caller: Caller,
    project_id: uuid.UUID,
    action: str,
    **body: Any,
) -> httpx.Response:
    """An action on the project, at its current version."""
    version = (await delivery.reload(project_id)).version
    return await client.post(
        f"{PROJECTS}/{project_id}/actions/{action}",
        headers=caller.headers,
        json={"version": version} | body,
    )


async def move(
    client: httpx.AsyncClient, caller: Caller, task_id: uuid.UUID, action: str, **body: Any
) -> httpx.Response:
    """An action on the task, at the version the caller sees."""
    read = await client.get(f"{TASKS}/{task_id}", headers=caller.headers)
    assert read.status_code == 200, read.text
    return await client.post(
        f"{TASKS}/{task_id}/actions/{action}",
        headers=caller.headers,
        json={"version": read.json()["version"]} | body,
    )
