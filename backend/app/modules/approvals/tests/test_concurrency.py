"""Races, with real commits on separate connections (D-089). Every approval transition is atomic:
two approvers never both decide a stage, and a record never starts two reviews.

These tests commit for real, so they delete what they create. The audit trail stays: it is
append-only.
"""

import asyncio
import uuid
from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.core.exceptions import AppError
from app.core.permissions import AccessContext, Grant
from app.core.security import Principal
from app.modules.access.tests.factories import AccessFactories
from app.modules.approvals import permissions
from app.modules.approvals.enums import ActionType, EscalationAction, ParallelMode
from app.modules.approvals.exceptions import ApprovalsError
from app.modules.approvals.models import (
    WorkflowInstance,
    WorkflowStep,
    WorkflowTask,
    WorkflowVersion,
)
from app.modules.approvals.services.escalation import escalate_overdue
from app.modules.approvals.services.tasks import TaskService
from app.modules.approvals.tests.support import (
    HookLog,
    Person,
    Review,
    Staff,
    published_workflow,
    subject,
    user_step,
)
from app.modules.organizations.interface import Organization
from app.modules.users.interface import User
from app.shared.models.base import Base
from app.shared.registries import ModuleRegistry
from app.shared.services.approvables import ApprovalSubject, Outcome
from app.shared.services.scope import DataScope

APPEND_ONLY = frozenset({"audit_events", "security_events"})


@dataclass(frozen=True)
class Race:
    sessions: async_sessionmaker[AsyncSession]
    organization_id: uuid.UUID
    requester: Person
    first: Person
    second: Person
    workflow_id: uuid.UUID


async def _purge(
    sessions: async_sessionmaker[AsyncSession], organization_id: uuid.UUID, users: list[uuid.UUID]
) -> None:
    async with sessions() as session:
        # The org's roles' grants carry no organization_id: the schema, not `access`, finds them.
        roles, grants = Base.metadata.tables["roles"], Base.metadata.tables["role_permissions"]
        mine = select(roles.c.id).where(roles.c.organization_id == organization_id)
        await session.execute(delete(grants).where(grants.c.role_id.in_(mine)))
        for table in reversed(Base.metadata.sorted_tables):
            if "organization_id" in table.c and table.name not in APPEND_ONLY:
                await session.execute(
                    delete(table).where(table.c.organization_id == organization_id)
                )
        await session.execute(delete(Organization).where(Organization.id == organization_id))
        await session.execute(delete(User).where(User.id.in_(users)))
        await session.commit()


@pytest.fixture
async def race(db_engine: AsyncEngine) -> AsyncIterator[Race]:
    """An organization whose any-stage workflow has two approvers, committed."""
    sessions = async_sessionmaker(db_engine, expire_on_commit=False, autoflush=False)
    factories = AccessFactories()
    async with sessions() as setup:
        org = await factories.organization_with_access(setup)
        staff = Staff(setup, factories, org)
        requester, first, second = [await staff.person() for _ in range(3)]
        steps = [
            user_step(1, first, mode=ParallelMode.ANY),
            user_step(1, second, mode=ParallelMode.ANY),
        ]
        workflow_id = await published_workflow(setup, org.organization_id, steps)
        await setup.commit()
    people = [org.user_id, requester.user_id, first.user_id, second.user_id]
    try:
        yield Race(sessions, org.organization_id, requester, first, second, workflow_id)
    finally:
        await _purge(sessions, org.organization_id, people)


def _access(race: Race, person: Person) -> AccessContext:
    grant = Grant(permissions.TASKS_ACT, DataScope.ORGANIZATION)
    return AccessContext(Principal(person.user_id), race.organization_id, grant)


async def _submitted(race: Race, registry: ModuleRegistry, record: ApprovalSubject) -> uuid.UUID:
    async with race.sessions() as session:
        instance = await Review(session, registry, race.organization_id).submit(
            record, race.workflow_id
        )
        await session.commit()
        return instance.id


async def _task_ids(
    race: Race, registry: ModuleRegistry, instance_id: uuid.UUID
) -> dict[uuid.UUID | None, uuid.UUID]:
    """The pending tasks by assignee, read before the race starts."""
    async with race.sessions() as session:
        instance = await session.get_one(WorkflowInstance, instance_id)
        pending = await Review(session, registry, race.organization_id).pending(instance)
        return {assignee: task.id for assignee, task in pending.items()}


async def _approve(race: Race, registry: ModuleRegistry, person: Person, task_id: uuid.UUID) -> str:
    async with race.sessions() as session:
        service = TaskService(session, _access(race, person), registry)
        read = await service.act(task_id, ActionType.APPROVE, None)
        return read.status


async def test_two_approvers_of_an_any_stage_never_both_decide(
    race: Race, registry: ModuleRegistry, hook_log: HookLog
) -> None:
    instance_id = await _submitted(race, registry, subject(race.organization_id, race.requester))
    tasks = await _task_ids(race, registry, instance_id)
    results = await asyncio.gather(
        *(
            _approve(race, registry, person, tasks[person.user_id])
            for person in (race.first, race.second)
        ),
        return_exceptions=True,
    )
    approved = [result for result in results if result == "approved"]
    refused = [result for result in results if isinstance(result, AppError)]
    assert (len(approved), len(refused)) == (1, 1), results
    assert refused[0].code == "invalid_state_transition"
    assert hook_log.kinds.count(Outcome.APPROVED) == 1
    async with race.sessions() as session:
        instance = await session.get_one(WorkflowInstance, instance_id)
        assert instance.status == "approved"


async def test_a_record_never_starts_two_reviews(race: Race, registry: ModuleRegistry) -> None:
    record = subject(race.organization_id, race.requester)
    results = await asyncio.gather(
        _submitted(race, registry, record),
        _submitted(race, registry, record),
        return_exceptions=True,
    )
    started = [result for result in results if isinstance(result, uuid.UUID)]
    refused = [result for result in results if isinstance(result, AppError)]
    assert (len(started), len(refused)) == (1, 1), results
    assert refused[0].code == ApprovalsError.ALREADY_SUBMITTED


async def test_escalation_skips_a_request_an_approver_holds(
    race: Race, registry: ModuleRegistry
) -> None:
    """The job never waits for an approver: the request comes back on the next run."""
    instance_id = await _submitted(race, registry, subject(race.organization_id, race.requester))
    async with race.sessions() as session:
        versions = select(WorkflowVersion.id).where(
            WorkflowVersion.workflow_definition_id == race.workflow_id
        )
        await session.execute(
            update(WorkflowStep)
            .where(WorkflowStep.workflow_version_id.in_(versions))
            .values(sla_hours=1, escalation_action=EscalationAction.NOTIFY)
        )
        await session.execute(
            update(WorkflowTask)
            .where(WorkflowTask.workflow_instance_id == instance_id)
            .values(due_at=datetime.now(UTC) - timedelta(hours=1))
        )
        await session.commit()
    async with race.sessions() as holder:
        locked = select(WorkflowInstance).where(WorkflowInstance.id == instance_id)
        await holder.execute(locked.with_for_update())
        assert await asyncio.wait_for(escalate_overdue(race.sessions, registry), timeout=5) == 0
        await holder.rollback()
    assert await escalate_overdue(race.sessions, registry) == 2
