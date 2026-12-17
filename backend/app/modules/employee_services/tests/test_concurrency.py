"""Races over an order, with real commits on separate connections (D-111).

These tests commit for real, so they delete what they create. The audit trail stays: it is
append-only.
"""

import asyncio
import uuid
from collections.abc import AsyncIterator, Coroutine
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.core.exceptions import AppError
from app.core.permissions import AccessContext, Grant
from app.core.security import Principal
from app.main import build_registry
from app.modules.access.tests.factories import AccessFactories
from app.modules.approvals.interface import GENERIC_REQUEST, InstanceChanged, InstanceStatus
from app.modules.approvals.tests.requests import kind_of_request, sent_generic_request
from app.modules.approvals.tests.support import Staff
from app.modules.employee_services.models import EmployeeService, ServiceOrder
from app.modules.employee_services.permissions import FULFIL
from app.modules.employee_services.schemas.orders import OrderComplete, OrderDecline
from app.modules.employee_services.services.opening import OrderOpener
from app.modules.employee_services.services.orders import OrderService
from app.modules.employee_services.tests.support import MODULES, switched_on
from app.shared.registries import ModuleRegistry
from app.shared.services.outbox import Event
from app.shared.services.scope import DataScope
from tests.support.purge import purge

NOW = datetime(2027, 3, 11, 15, tzinfo=UTC)


@dataclass(frozen=True)
class Race:
    sessions: async_sessionmaker[AsyncSession]
    registry: ModuleRegistry
    organization_id: uuid.UUID
    request_id: uuid.UUID
    workers: tuple[uuid.UUID, uuid.UUID]

    async def opened(self) -> None:
        """One delivery of the approval."""
        payload = InstanceChanged(
            workflow_instance_id=uuid.uuid7(),
            entity_type=GENERIC_REQUEST,
            entity_id=self.request_id,
            requester_user_id=uuid.uuid7(),
            status=InstanceStatus.APPROVED,
        )
        event = Event(
            id=uuid.uuid7(),
            type="approvals.instance.approved",
            occurred_at=NOW,
            organization_id=self.organization_id,
            aggregate_id=payload.workflow_instance_id,
            payload=payload,
            attempt=1,
        )
        async with self.sessions() as session:
            await OrderOpener(self.registry)(session, event)
            await session.commit()

    async def orders(self) -> list[ServiceOrder]:
        async with self.sessions() as session:
            statement = select(ServiceOrder).where(
                ServiceOrder.organization_id == self.organization_id
            )
            return list((await session.execute(statement)).scalars())

    async def act(self, worker: uuid.UUID, action: str, order: ServiceOrder) -> ServiceOrder:
        async def nothing(permission: str) -> Grant | None:
            return None

        grant = Grant(FULFIL, DataScope.ORGANIZATION)
        access = AccessContext(Principal(worker), self.organization_id, grant, nothing)
        async with self.sessions() as session:
            service = OrderService(session, access, NOW)
            if action == "start":
                return await service.start(order.id, order.version)
            if action == "complete":
                done = OrderComplete(version=order.version, note="Synthetic")
                return await service.complete(order.id, done)
            declined = OrderDecline(version=order.version, note="Synthetic")
            return await service.decline(order.id, declined)


@pytest.fixture
async def race(db_engine: AsyncEngine) -> AsyncIterator[Race]:
    """An approved request for a service, and two people who do what is asked for."""
    registry = build_registry(MODULES)
    switched_on(registry)
    sessions = async_sessionmaker(db_engine, expire_on_commit=False, autoflush=False)
    factories = AccessFactories()
    async with sessions() as setup:
        org = await factories.organization_with_access(setup)
        staff = Staff(setup, factories, org)
        requester, first, second = [await staff.person() for _ in range(3)]
        type_id = await kind_of_request(setup, org.organization_id)
        service = EmployeeService(
            organization_id=org.organization_id,
            request_type_id=type_id,
            category="documents",
            department_id=org.department_id,
        )
        setup.add(service)
        request_id = await sent_generic_request(setup, org.organization_id, requester, type_id)
        await setup.commit()
    workers = (first.user_id, second.user_id)
    try:
        yield Race(sessions, registry, org.organization_id, request_id, workers)
    finally:
        await purge(sessions, org.organization_id, [org.user_id, requester.user_id, *workers])


async def outcomes(*attempts: Coroutine[Any, Any, Any]) -> list[str]:
    """Each attempt's error code, or `done`, sorted."""
    results = await asyncio.gather(*attempts, return_exceptions=True)
    unexpected = [
        r for r in results if isinstance(r, BaseException) and not isinstance(r, AppError)
    ]
    assert not unexpected, unexpected
    return sorted(str(r.code) if isinstance(r, AppError) else "done" for r in results)


async def test_two_deliveries_at_once_open_one_order(race: Race) -> None:
    """The slower one fails, and the outbox tries it again."""
    results = await asyncio.gather(race.opened(), race.opened(), return_exceptions=True)
    failed = [each for each in results if each is not None]
    assert all(isinstance(each, IntegrityError) for each in failed)
    await race.opened()
    assert len(await race.orders()) == 1


async def test_two_people_at_once(race: Race) -> None:
    """Both saw it open. One starts it, or closes it, and the other is told that it changed."""
    await race.opened()
    one, other = race.workers
    [order] = await race.orders()
    started = await outcomes(race.act(one, "start", order), race.act(other, "start", order))
    assert started == ["done", "version_conflict"]
    [order] = await race.orders()
    closed = await outcomes(race.act(one, "complete", order), race.act(other, "decline", order))
    assert closed == ["done", "version_conflict"]
    [order] = await race.orders()
    assert order.assignee_user_id == (one if order.status == "done" else other)
