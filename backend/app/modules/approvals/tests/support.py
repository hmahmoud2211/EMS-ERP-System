"""Test support for the approval engine: a synthetic approvable type, staff, and workflows.

The type `approvals.test_request` stands for any module's record. Its hook records every outcome,
so tests can see what the owning module would have been told. People are synthetic accounts with
employee records in the organization, so they are members who can approve (Rule §24).
"""

import uuid
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any, Final

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.access.tests.factories import AccessFactories, AccessRecords
from app.modules.approvals import permissions
from app.modules.approvals.enums import (
    ActionType,
    EscalationAction,
    ParallelMode,
    TaskStatus,
    VersionStatus,
)
from app.modules.approvals.models import (
    WorkflowAction,
    WorkflowDefinition,
    WorkflowInstance,
    WorkflowStep,
    WorkflowTask,
    WorkflowVersion,
)
from app.modules.approvals.repositories.instances import InstanceRepository
from app.modules.approvals.services.engine import Engine
from app.modules.approvals.services.submissions import Submissions
from app.modules.organizations.interface import Department
from app.shared.registries import ModuleRegistry
from app.shared.services.approvables import (
    ApprovableType,
    ApprovalOutcome,
    ApprovalSubject,
    Fact,
    FactKind,
    Outcome,
)
from tests.support.access import Caller, GrantTable

TEST_TYPE: Final = "approvals.test_request"
OTHER_TYPE: Final = "approvals.test_other"
FACTS: Final = (
    Fact("category", FactKind.CHOICE, ("it", "travel")),
    Fact("urgent", FactKind.BOOLEAN),
)
MODULES: Final = ("users", "organizations", "employees", "access", "settings", "approvals")


@dataclass
class HookLog:
    """Every outcome the engine told the owning module about, in order."""

    outcomes: list[ApprovalOutcome] = field(default_factory=list)

    async def __call__(self, _: AsyncSession, outcome: ApprovalOutcome) -> None:
        self.outcomes.append(outcome)

    @property
    def kinds(self) -> list[Outcome]:
        return [outcome.outcome for outcome in self.outcomes]


def extend_with(log: HookLog) -> Callable[[ModuleRegistry], None]:
    """Registers the synthetic types."""

    def extend(registry: ModuleRegistry) -> None:
        registry.approvals.add_types(
            "approvals",
            ApprovableType(TEST_TYPE, hook=log, facts=FACTS),
            ApprovableType(OTHER_TYPE, hook=log),
        )

    return extend


@dataclass(frozen=True)
class Person:
    user_id: uuid.UUID
    employee_id: uuid.UUID


@dataclass
class Staff:
    """Creates people in one organization, with the shared factories (their codes are unique)."""

    session: AsyncSession
    factories: AccessFactories
    records: AccessRecords

    async def person(
        self,
        *,
        manager: Person | None = None,
        department_id: uuid.UUID | None = None,
        head: bool = False,
        **account: Any,
    ) -> Person:
        user = await self.factories.users.create(self.session, **account)
        placement: dict[str, Any] = {"is_department_head": head}
        if department_id is not None:
            placement |= {"department_id": department_id, "team_id": None}
        employee = await self.factories.employees.placed_in(
            self.session,
            self.records,
            user_id=user.id,
            manager_employee_id=manager.employee_id if manager else None,
            **placement,
        )
        return Person(user.id, employee.id)

    async def department(self, parent_id: uuid.UUID | None = None) -> uuid.UUID:
        """A sub-department of `parent_id`, by default of the records' department."""
        parent = await self.session.get_one(Department, parent_id or self.records.department_id)
        department = await self.factories.departments.create(self.session, parent=parent)
        return department.id


def step(
    order: int,
    resolver: str,
    config: dict[str, Any] | None = None,
    *,
    mode: ParallelMode = ParallelMode.ALL,
    condition: dict[str, Any] | None = None,
    sla_hours: int | None = None,
    escalation: EscalationAction = EscalationAction.NONE,
    name: str | None = None,
) -> dict[str, Any]:
    return {
        "step_order": order,
        "parallel_mode": mode,
        "name_en": name or f"Synthetic step {order} ({resolver})",
        "resolver_type": resolver,
        "resolver_config": config or {},
        "condition": condition,
        "sla_hours": sla_hours,
        "escalation_action": escalation,
    }


def user_step(order: int, person: Person, **options: Any) -> dict[str, Any]:
    return step(order, "specific_user", {"user_id": str(person.user_id)}, **options)


async def add_version(
    session: AsyncSession,
    definition: WorkflowDefinition,
    steps: Sequence[dict[str, Any]],
    version_no: int = 1,
) -> WorkflowVersion:
    """A published version with these steps; the caller retires any earlier one first."""
    version = WorkflowVersion(
        id=uuid.uuid7(),
        organization_id=definition.organization_id,
        workflow_definition_id=definition.id,
        version_no=version_no,
        status=VersionStatus.PUBLISHED,
        published_at=datetime.now(UTC),
    )
    session.add(version)
    await session.flush()
    for values in steps:
        session.add(
            WorkflowStep(
                organization_id=definition.organization_id,
                workflow_version_id=version.id,
                **values,
            )
        )
    await session.flush()
    return version


async def published_workflow(
    session: AsyncSession,
    organization_id: uuid.UUID,
    steps: Sequence[dict[str, Any]],
    *,
    entity_type: str = TEST_TYPE,
    cancellable_in_review: bool = False,
) -> uuid.UUID:
    """A workflow whose version 1, with these steps, is published. Returns its id."""
    definition = WorkflowDefinition(
        id=uuid.uuid7(),
        organization_id=organization_id,
        code=f"synthetic_{uuid.uuid7().hex[-12:]}",
        name_en="Synthetic workflow",
        entity_type=entity_type,
        cancellable_in_review=cancellable_in_review,
    )
    session.add(definition)
    await session.flush()
    await add_version(session, definition, steps)
    return definition.id


def subject(
    organization_id: uuid.UUID,
    requester: Person,
    *,
    entity_id: uuid.UUID | None = None,
    amount: str | None = None,
    currency: str | None = None,
    prepared_by: Person | None = None,
    **facts: Any,
) -> ApprovalSubject:
    return ApprovalSubject(
        entity_type=TEST_TYPE,
        entity_id=entity_id or uuid.uuid7(),
        organization_id=organization_id,
        requester_user_id=requester.user_id,
        reference=f"TR-{uuid.uuid7().hex[-6:].upper()}",
        prepared_by_user_id=prepared_by.user_id if prepared_by else None,
        amount=Decimal(amount) if amount is not None else None,
        currency_code=currency or ("EGP" if amount is not None else None),
        facts=facts,
    )


@dataclass
class Review:
    """Drives the engine as the owning module and the approvers would, in the test's session."""

    session: AsyncSession
    registry: ModuleRegistry
    organization_id: uuid.UUID

    def submissions(self) -> Submissions:
        return Submissions(self.session, self.registry)

    async def submit(self, subject: ApprovalSubject, workflow_id: uuid.UUID) -> WorkflowInstance:
        return await self.submissions().submit(subject, workflow_id)

    async def tasks(self, instance: WorkflowInstance) -> list[WorkflowTask]:
        statement = (
            select(WorkflowTask)
            .where(WorkflowTask.workflow_instance_id == instance.id)
            .order_by(WorkflowTask.id)
            .execution_options(populate_existing=True)
        )
        return list((await self.session.execute(statement)).scalars())

    async def pending(self, instance: WorkflowInstance) -> dict[uuid.UUID | None, WorkflowTask]:
        """The pending tasks by assignee."""
        tasks = await self.tasks(instance)
        return {t.assignee_user_id: t for t in tasks if t.status == TaskStatus.PENDING}

    async def statuses(self, instance: WorkflowInstance) -> list[tuple[uuid.UUID | None, str]]:
        return [(task.assignee_user_id, task.status) for task in await self.tasks(instance)]

    async def decide(
        self,
        instance: WorkflowInstance,
        approver: Person,
        action: ActionType = ActionType.APPROVE,
        comment: str | None = None,
        *,
        by: Person | None = None,
    ) -> None:
        """The approver, or `by` on their behalf, decides their pending task, as `TaskService.act`
        has the engine do."""
        repository = InstanceRepository(self.session, self.organization_id)
        tasks = await repository.tasks(instance.id, lock=True)
        task = next(
            t
            for t in tasks
            if t.assignee_user_id == approver.user_id and t.status == TaskStatus.PENDING
        )
        engine = Engine(self.session, self.registry)
        await engine.decide(
            instance,
            tasks,
            task,
            action,
            actor=(by or approver).user_id,
            on_behalf_of=approver.user_id if by else None,
            comment=comment,
        )
        await self.session.flush()

    async def actions(self, instance: WorkflowInstance) -> list[str]:
        statement = (
            select(WorkflowAction.action)
            .where(WorkflowAction.workflow_instance_id == instance.id)
            .order_by(WorkflowAction.id)
        )
        return list((await self.session.execute(statement)).scalars())


async def approval_of(session: AsyncSession, entity_id: uuid.UUID) -> WorkflowInstance:
    """The record's only approval, for the tests of the module that owns the record."""
    statement = (
        select(WorkflowInstance)
        .where(WorkflowInstance.entity_id == entity_id)
        .execution_options(populate_existing=True)
    )
    return (await session.execute(statement)).scalar_one()


async def latest_approval(session: AsyncSession, entity_id: uuid.UUID) -> WorkflowInstance:
    """The record's latest approval, for a record approved more than once."""
    statement = (
        select(WorkflowInstance)
        .where(WorkflowInstance.entity_id == entity_id)
        .order_by(WorkflowInstance.id.desc())
        .limit(1)
        .execution_options(populate_existing=True)
    )
    return (await session.execute(statement)).scalar_one()


async def assignees(session: AsyncSession, instance_id: uuid.UUID) -> list[uuid.UUID | None]:
    """Whom the approval's tasks are for, in order: None where nobody may approve."""
    statement = (
        select(WorkflowTask.assignee_user_id)
        .where(WorkflowTask.workflow_instance_id == instance_id)
        .order_by(WorkflowTask.id)
    )
    return list((await session.execute(statement)).scalars())


async def approvals_of(session: AsyncSession, entity_id: uuid.UUID) -> list[str]:
    """The status of each approval the record had, oldest first."""
    statement = (
        select(WorkflowInstance.status)
        .where(WorkflowInstance.entity_id == entity_id)
        .order_by(WorkflowInstance.id)
    )
    return list((await session.execute(statement)).scalars())


async def latest_task(session: AsyncSession, person: Person) -> uuid.UUID:
    """The person's latest approval task."""
    statement = (
        select(WorkflowTask.id)
        .where(WorkflowTask.assignee_user_id == person.user_id)
        .order_by(WorkflowTask.id.desc())
        .limit(1)
    )
    return (await session.execute(statement)).scalar_one()


def caller(grants: GrantTable, organization_id: uuid.UUID, person: Person, *codes: str) -> Caller:
    """The person as an API caller holding `codes`, by default `approvals.tasks.act`."""
    grants.grant(person.user_id, organization_id, *(codes or (permissions.TASKS_ACT,)))
    return Caller(person.user_id, organization_id)
