"""Races, with real commits on separate connections (D-135, D-136).

These tests commit for real, so they delete what they create. The audit trail stays: it is
append-only.
"""

import asyncio
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.core.exceptions import AppError
from app.core.permissions import AccessContext, Grant
from app.core.security import Principal
from app.main import build_registry
from app.modules.access.tests.factories import AccessFactories
from app.modules.approvals.tests.support import Staff
from app.modules.contracts.tests.support import Contracting
from app.modules.crm.tests.support import SalesOffice
from app.modules.projects.enums import CostType
from app.modules.projects.models import Project, ProjectTask
from app.modules.projects.permissions import CREATE
from app.modules.projects.schemas.budgets import ProjectBudgetCreate, ProjectBudgetLineInput
from app.modules.projects.schemas.projects import ProjectCreate
from app.modules.projects.schemas.tasks import ProjectTaskCreate, ProjectTaskUpdate
from app.modules.projects.services.access import ProjectDesk
from app.modules.projects.services.budget_access import BudgetDesk
from app.modules.projects.services.budgets import BudgetService
from app.modules.projects.services.projects import ProjectService
from app.modules.projects.services.task_access import TaskDesk
from app.modules.projects.services.tasks import TaskService
from app.modules.projects.tests.support import MODULES, Delivery
from app.modules.sales.tests.support import Quoting
from app.modules.tenders.tests.support import Tendering
from app.shared.registries import ModuleRegistry
from app.shared.services.scope import DataScope
from tests.support.access import GrantTable
from tests.support.purge import purge


@dataclass(frozen=True)
class Race:
    sessions: async_sessionmaker[AsyncSession]
    registry: ModuleRegistry
    caller: AccessContext
    body: dict[str, Any]
    project_id: uuid.UUID
    task_ids: tuple[uuid.UUID, uuid.UUID]

    async def start(self) -> str:
        """The outcome of starting a project from the contract: an error code, or `done`."""
        async with self.sessions() as session:
            service = ProjectService(ProjectDesk(session, self.registry, self.caller))
            return await _outcome(service.create(ProjectCreate.model_validate(self.body)))

    async def budget(self) -> str:
        async with self.sessions() as session:
            desk = BudgetDesk(ProjectDesk(session, self.registry, self.caller))
            line = ProjectBudgetLineInput(cost_type=CostType.MATERIAL, amount=Decimal(100))
            payload = ProjectBudgetCreate(lines=[line])
            return await _outcome(BudgetService(desk).create(self.project_id, payload))

    async def plan(self, change: Callable[[TaskService], Awaitable[object]]) -> str:
        async with self.sessions() as session:
            desk = TaskDesk(ProjectDesk(session, self.registry, self.caller))
            return await _outcome(change(TaskService(desk)))


async def _outcome(change: Awaitable[object]) -> str:
    try:
        await change
    except AppError as error:
        return str(error.code)
    return "done"


@pytest.fixture
async def race(db_engine: AsyncEngine) -> AsyncIterator[Race]:
    sessions = async_sessionmaker(db_engine, expire_on_commit=False, autoflush=False)
    factories = AccessFactories()
    async with sessions() as setup:
        org = await factories.organization_with_access(setup)
        office = SalesOffice(setup, Staff(setup, factories, org), GrantTable())
        delivery = Delivery(Contracting(Tendering(Quoting(office))))
        owner = await delivery.person()
        body = await delivery.body(await delivery.signed(owner))
        project_id = await delivery.project(owner)
        task_ids = (await delivery.task(project_id), await delivery.task(project_id))

    async def everything(permission: str) -> Grant:
        return Grant(permission, DataScope.ORGANIZATION)

    grant = Grant(CREATE, DataScope.ORGANIZATION)
    caller = AccessContext(Principal(owner.user_id), org.organization_id, grant, everything)
    try:
        yield Race(sessions, build_registry(MODULES), caller, body, project_id, task_ids)
    finally:
        await purge(sessions, org.organization_id, [org.user_id, owner.user_id])


async def test_a_contract_started_twice_at_once_has_one_project(race: Race) -> None:
    """Whichever comes first: the other sees the project, or the database refuses a second."""
    outcomes = sorted(await asyncio.gather(race.start(), race.start()))
    assert outcomes in (["done", "duplicate_record"], ["done", "projects.contract_has_project"])
    async with race.sessions() as session:
        contract_id = uuid.UUID(race.body["contract_id"])
        statement = select(func.count()).where(Project.contract_id == contract_id)
        assert (await session.execute(statement)).scalar_one() == 1


async def test_two_dependencies_at_once_never_close_a_loop(race: Race) -> None:
    """Each is fine alone, so the second has to see the first."""

    def depend(task_id: uuid.UUID, other: uuid.UUID) -> Awaitable[str]:
        payload = ProjectTaskUpdate(version=1, depends_on_ids=[other])
        return race.plan(lambda tasks: tasks.update(task_id, payload))

    first, second = race.task_ids
    outcomes = await asyncio.gather(depend(first, second), depend(second, first))
    assert sorted(outcomes) == ["done", "projects.task_loop"]


async def test_tasks_added_at_once_have_numbers_of_their_own(race: Race) -> None:
    payload = ProjectTaskCreate(title="Synthetic wiring")
    outcomes = await asyncio.gather(
        *(race.plan(lambda tasks: tasks.add(race.project_id, payload)) for _ in range(4))
    )
    assert outcomes == ["done"] * 4
    async with race.sessions() as session:
        numbers = select(ProjectTask.task_no).where(ProjectTask.project_id == race.project_id)
        assert sorted((await session.scalars(numbers)).all()) == [1, 2, 3, 4, 5, 6]


async def test_one_budget_is_prepared_at_a_time(race: Race) -> None:
    outcomes = sorted(await asyncio.gather(race.budget(), race.budget()))
    assert outcomes == ["done", "projects.budget_in_preparation"]
