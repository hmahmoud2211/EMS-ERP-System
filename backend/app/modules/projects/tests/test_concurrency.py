"""Races, with real commits on separate connections (D-135).

These tests commit for real, so they delete what they create. The audit trail stays: it is
append-only.
"""

import asyncio
import uuid
from collections.abc import AsyncIterator
from dataclasses import dataclass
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
from app.modules.projects.models import Project
from app.modules.projects.permissions import CREATE
from app.modules.projects.schemas.projects import ProjectCreate
from app.modules.projects.services.access import ProjectDesk
from app.modules.projects.services.projects import ProjectService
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

    async def start(self) -> str:
        """The outcome of starting a project from the contract: an error code, or `done`."""
        async with self.sessions() as session:
            desk = ProjectDesk(session, self.registry, self.caller)
            try:
                await ProjectService(desk).create(ProjectCreate.model_validate(self.body))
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

    async def everything(permission: str) -> Grant:
        return Grant(permission, DataScope.ORGANIZATION)

    grant = Grant(CREATE, DataScope.ORGANIZATION)
    caller = AccessContext(Principal(owner.user_id), org.organization_id, grant, everything)
    try:
        yield Race(sessions, build_registry(MODULES), caller, body)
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
