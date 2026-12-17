"""Races, with real commits on separate connections (D-121, D-122).

These tests commit for real, so they delete what they create. The audit trail stays: it is
append-only.
"""

import asyncio
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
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
from app.modules.crm.models import Customer, CustomerContact, Opportunity
from app.modules.crm.permissions import CREATE
from app.modules.crm.schemas.catalogs import StageUpdate
from app.modules.crm.schemas.contacts import ContactCreate
from app.modules.crm.schemas.customers import CustomerCreate
from app.modules.crm.schemas.leads import LeadQualify
from app.modules.crm.schemas.opportunities import OpportunityCreate, OpportunityMove
from app.modules.crm.services.access import CrmDesk
from app.modules.crm.services.contacts import ContactService
from app.modules.crm.services.customers import CustomerService
from app.modules.crm.services.opportunities import OpportunityService
from app.modules.crm.services.qualification import Qualification
from app.modules.crm.services.stages import StageService
from app.modules.crm.tests.support import MODULES, SalesOffice
from app.modules.organizations.interface import RecordStatus
from app.shared.registries import ModuleRegistry
from app.shared.services.scope import DataScope
from tests.support.access import GrantTable
from tests.support.purge import purge


@dataclass(frozen=True)
class Race:
    sessions: async_sessionmaker[AsyncSession]
    registry: ModuleRegistry
    organization_id: uuid.UUID
    user_id: uuid.UUID
    customer_id: uuid.UUID
    lead_id: uuid.UUID
    opportunity_id: uuid.UUID
    stages: dict[str, uuid.UUID]

    def access(self) -> AccessContext:
        async def everything(permission: str) -> Grant:
            return Grant(permission, DataScope.ORGANIZATION)

        grant = Grant(CREATE, DataScope.ORGANIZATION)
        return AccessContext(Principal(self.user_id), self.organization_id, grant, everything)

    def desk(self, session: AsyncSession) -> CrmDesk:
        return CrmDesk(session, self.registry, self.access())

    async def twice(self, work: Callable[[CrmDesk], Awaitable[object]]) -> list[str]:
        """The outcomes of two who do it at once."""
        return await self.both(work, work)

    async def both(self, *work: Callable[[CrmDesk], Awaitable[object]]) -> list[str]:
        """The outcome of each of those who work at once: an error code, or `done`."""

        async def attempt(one: Callable[[CrmDesk], Awaitable[object]]) -> str:
            async with self.sessions() as session:
                try:
                    await one(self.desk(session))
                except AppError as error:
                    return str(error.code)
                return "done"

        return sorted(await asyncio.gather(*(attempt(one) for one in work)))


@pytest.fixture
async def race(db_engine: AsyncEngine) -> AsyncIterator[Race]:
    sessions = async_sessionmaker(db_engine, expire_on_commit=False, autoflush=False)
    factories = AccessFactories()
    async with sessions() as setup:
        org = await factories.organization_with_access(setup)
        office = SalesOffice(setup, Staff(setup, factories, org), GrantTable())
        person = await office.person()
        customer_id = await office.customer(person)
        stages = await office.stages()
        lead_id = await office.lead(person)
        opportunity_id = await office.opportunity(person, customer_id=customer_id)
    registry = build_registry(MODULES)
    try:
        yield Race(
            sessions,
            registry,
            org.organization_id,
            person.user_id,
            customer_id,
            lead_id,
            opportunity_id,
            stages,
        )
    finally:
        await purge(sessions, org.organization_id, [org.user_id, person.user_id])


async def test_two_who_add_the_same_customer_at_once_add_it_once(race: Race) -> None:
    payload = CustomerCreate(name_en="Synthetic twin")
    outcomes = await race.twice(lambda desk: CustomerService(desk).create(payload))
    assert outcomes == ["crm.customer_exists", "done"]


async def test_two_new_primary_contacts_take_turns(race: Race) -> None:
    payload = ContactCreate(name="Synthetic contact", is_primary=True)
    outcomes = await race.twice(lambda desk: ContactService(desk).create(race.customer_id, payload))
    assert outcomes == ["done", "done"]
    async with race.sessions() as session:
        statement = select(func.count()).where(
            CustomerContact.customer_id == race.customer_id, CustomerContact.is_primary
        )
        assert (await session.execute(statement)).scalar_one() == 1
        customer = await session.get_one(Customer, race.customer_id)
        assert customer.version == 1


async def test_a_lead_is_qualified_once(race: Race) -> None:
    payload = LeadQualify(version=1)
    outcomes = await race.twice(lambda desk: Qualification(desk).qualify(race.lead_id, payload))
    assert outcomes == ["done", "version_conflict"]
    async with race.sessions() as session:
        statement = select(func.count()).where(Opportunity.lead_id == race.lead_id)
        assert (await session.execute(statement)).scalar_one() == 1


async def test_nothing_moves_into_a_stage_that_goes_out_of_use(race: Race) -> None:
    """Whichever comes first: the stage is occupied, or it is out of use."""
    quotation = race.stages["Quotation"]
    retire = StageUpdate(version=1, active=False)
    moved = OpportunityMove(version=1, stage_id=quotation)
    outcomes = await race.both(
        lambda desk: StageService(desk.session, race.access()).update(quotation, retire),
        lambda desk: OpportunityService(desk).move(race.opportunity_id, moved),
    )
    assert outcomes in (["crm.stage_occupied", "done"], ["done", "validation_error"])


async def test_nothing_is_opened_for_a_customer_that_goes_out_of_use(race: Race) -> None:
    async with race.sessions() as session:
        owner = Customer.organization_id == race.organization_id
        statement = select(Customer).where(owner, Customer.id == race.customer_id)
        customer = (await session.execute(statement)).scalar_one()
        opportunity = await session.get_one(Opportunity, race.opportunity_id)
        await session.delete(opportunity)
        await session.commit()
    opening = OpportunityCreate(title="Synthetic", customer_id=race.customer_id)
    outcomes = await race.both(
        lambda desk: CustomerService(desk).set_status(
            race.customer_id, RecordStatus.INACTIVE, customer.version
        ),
        lambda desk: OpportunityService(desk).create(opening),
    )
    assert outcomes in (["crm.open_business", "done"], ["done", "validation_error"])
