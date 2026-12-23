"""Races, with real commits on separate connections (D-130).

These tests commit for real, so they delete what they create. The audit trail stays: it is
append-only.
"""

import asyncio
import uuid
from collections.abc import AsyncIterator
from dataclasses import dataclass

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.core.exceptions import AppError
from app.core.permissions import AccessContext, Grant
from app.core.security import Principal
from app.main import build_registry
from app.modules.access.tests.factories import AccessFactories
from app.modules.approvals.tests.support import Staff
from app.modules.contracts.models import Contract
from app.modules.contracts.permissions import CREATE
from app.modules.contracts.schemas.contracts import CustomerContractCreate
from app.modules.contracts.services.access import ContractDesk
from app.modules.contracts.services.contracts import ContractService
from app.modules.contracts.tests.support import MODULES, switched_on
from app.modules.crm.tests.support import SalesOffice
from app.modules.sales.tests.support import Quoting
from app.shared.registries import ModuleRegistry
from app.shared.services.scope import DataScope
from tests.support.access import GrantTable
from tests.support.purge import purge


@dataclass(frozen=True)
class Race:
    sessions: async_sessionmaker[AsyncSession]
    registry: ModuleRegistry
    caller: AccessContext
    quotation_id: uuid.UUID

    async def convert(self) -> str:
        """The outcome of one conversion: an error code, or `done`."""
        async with self.sessions() as session:
            desk = ContractDesk(session, self.registry, self.caller)
            payload = CustomerContractCreate(quotation_id=self.quotation_id)
            try:
                await ContractService(desk).create(payload)
            except AppError as error:
                return str(error.code)
            return "done"


@pytest.fixture
async def race(db_engine: AsyncEngine) -> AsyncIterator[Race]:
    sessions = async_sessionmaker(db_engine, expire_on_commit=False, autoflush=False)
    factories = AccessFactories()
    async with sessions() as setup:
        org = await factories.organization_with_access(setup)
        quoting = Quoting(SalesOffice(setup, Staff(setup, factories, org), GrantTable()))
        owner = await quoting.office.person()
        quotation_id = await quoting.quotation(owner, "accepted")

    async def everything(permission: str) -> Grant:
        return Grant(permission, DataScope.ORGANIZATION)

    grant = Grant(CREATE, DataScope.ORGANIZATION)
    caller = AccessContext(Principal(owner.user_id), org.organization_id, grant, everything)
    registry = build_registry(MODULES)
    switched_on(registry)
    try:
        yield Race(sessions, registry, caller, quotation_id)
    finally:
        await purge(sessions, org.organization_id, [org.user_id, owner.user_id])


async def test_a_quotation_converted_twice_at_once_becomes_one_contract(race: Race) -> None:
    """Whichever comes first: the other sees the contract, or the database refuses a second."""
    outcomes = sorted(await asyncio.gather(race.convert(), race.convert()))
    assert outcomes in (["contracts.already_converted", "done"], ["done", "duplicate_record"])
    async with race.sessions() as session:
        statement = select(func.count()).where(Contract.quotation_id == race.quotation_id)
        assert (await session.execute(statement)).scalar_one() == 1
