"""Queries for workflow instances, their tasks, and their actions. Never commits (Rule §11).

An action locks the instance first and its tasks second, the same order everywhere, so two
approvers of one stage, or an approver and the escalation job, never interleave.
"""

import uuid
from collections.abc import Collection
from datetime import datetime
from typing import Any

from sqlalchemy import ColumnElement, Select, and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import QueryableAttribute

from app.modules.approvals.enums import OPEN_STATUSES, TaskStatus
from app.modules.approvals.models import (
    ApprovalDelegation,
    WorkflowAction,
    WorkflowInstance,
    WorkflowTask,
)
from app.shared.services.query import ListQuery, Page, paginate


def _locked[RowT: Any](statement: Select[RowT], lock: bool) -> Select[RowT]:
    if not lock:
        return statement
    return statement.with_for_update().execution_options(populate_existing=True)


def covers(
    now: datetime, request_type_id: QueryableAttribute[uuid.UUID | None] | uuid.UUID | None
) -> ColumnElement[bool]:
    """A delegation running now, for every request type or for this one (D-090)."""
    return and_(
        ApprovalDelegation.revoked_at.is_(None),
        ApprovalDelegation.starts_at <= now,
        ApprovalDelegation.ends_at > now,
        or_(
            ApprovalDelegation.request_type_id.is_(None),
            ApprovalDelegation.request_type_id == request_type_id,
        ),
    )


def delegators_of(
    organization_id: uuid.UUID,
    delegate_user_id: uuid.UUID,
    now: datetime,
    request_type_id: QueryableAttribute[uuid.UUID | None] | uuid.UUID | None,
) -> Select[uuid.UUID]:
    """Whose tasks of a request of `request_type_id` the user may act on now."""
    return select(ApprovalDelegation.delegator_user_id).where(
        ApprovalDelegation.organization_id == organization_id,
        ApprovalDelegation.delegate_user_id == delegate_user_id,
        covers(now, request_type_id),
    )


class InstanceRepository:
    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        self.session = session
        self.organization_id = organization_id

    def _instances(self) -> Select[WorkflowInstance]:
        return select(WorkflowInstance).where(
            WorkflowInstance.organization_id == self.organization_id
        )

    async def instance(
        self, instance_id: uuid.UUID, *, lock: bool = False
    ) -> WorkflowInstance | None:
        statement = self._instances().where(WorkflowInstance.id == instance_id)
        return (await self.session.execute(_locked(statement, lock))).scalar_one_or_none()

    async def open_for(
        self, entity_type: str, entity_id: uuid.UUID, *, lock: bool = False
    ) -> WorkflowInstance | None:
        """The record's approval in progress (in review or returned), if any."""
        statement = self._instances().where(
            WorkflowInstance.entity_type == entity_type,
            WorkflowInstance.entity_id == entity_id,
            WorkflowInstance.status.in_(OPEN_STATUSES),
        )
        return (await self.session.execute(_locked(statement, lock))).scalar_one_or_none()

    async def latest_for(self, entity_type: str, entity_id: uuid.UUID) -> WorkflowInstance | None:
        """The record's latest approval, whatever its status."""
        statement = (
            self._instances()
            .where(
                WorkflowInstance.entity_type == entity_type,
                WorkflowInstance.entity_id == entity_id,
            )
            .order_by(WorkflowInstance.submitted_at.desc(), WorkflowInstance.id.desc())
            .limit(1)
        )
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def instances_by_id(
        self, instance_ids: Collection[uuid.UUID]
    ) -> dict[uuid.UUID, WorkflowInstance]:
        if not instance_ids:
            return {}
        statement = self._instances().where(WorkflowInstance.id.in_(instance_ids))
        rows = (await self.session.execute(statement)).scalars()
        return {instance.id: instance for instance in rows}

    async def visible_instance(
        self, instance_id: uuid.UUID, visible: ColumnElement[bool] | None
    ) -> WorkflowInstance | None:
        statement = self._instances().where(WorkflowInstance.id == instance_id)
        if visible is not None:
            statement = statement.where(visible)
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def page(
        self, visible: ColumnElement[bool] | None, query: ListQuery
    ) -> Page[WorkflowInstance]:
        statement = self._instances()
        if visible is not None:
            statement = statement.where(visible)
        return await paginate(self.session, statement, query)

    def _tasks(self) -> Select[WorkflowTask]:
        return select(WorkflowTask).where(WorkflowTask.organization_id == self.organization_id)

    async def task(self, task_id: uuid.UUID, *, lock: bool = False) -> WorkflowTask | None:
        statement = self._tasks().where(WorkflowTask.id == task_id)
        return (await self.session.execute(_locked(statement, lock))).scalar_one_or_none()

    async def tasks(
        self, instance_id: uuid.UUID, *, pending: bool = False, lock: bool = False
    ) -> list[WorkflowTask]:
        statement = self._tasks().where(WorkflowTask.workflow_instance_id == instance_id)
        if pending:
            statement = statement.where(WorkflowTask.status == TaskStatus.PENDING)
        statement = _locked(statement.order_by(WorkflowTask.id), lock)
        return list((await self.session.execute(statement)).scalars())

    def _theirs(self, user_id: uuid.UUID, now: datetime) -> ColumnElement[bool]:
        """Tasks assigned to the user, or to someone whose delegation to them runs now."""
        delegators = delegators_of(
            self.organization_id, user_id, now, WorkflowInstance.request_type_id
        )
        return or_(
            WorkflowTask.assignee_user_id == user_id, WorkflowTask.assignee_user_id.in_(delegators)
        )

    def involving(self, user_id: uuid.UUID, now: datetime) -> ColumnElement[bool]:
        """Approvals the user asked for, prepared, or has a task in, whatever became of it."""
        tasks = self._tasks().where(
            WorkflowTask.workflow_instance_id == WorkflowInstance.id, self._theirs(user_id, now)
        )
        return or_(
            WorkflowInstance.requester_user_id == user_id,
            WorkflowInstance.prepared_by_user_id == user_id,
            tasks.correlate(WorkflowInstance).exists(),
        )

    def _tasks_about(
        self, user_id: uuid.UUID, entity_type: str, entity_id: uuid.UUID, now: datetime
    ) -> Select[WorkflowTask]:
        return (
            self._tasks()
            .join(WorkflowInstance, WorkflowInstance.id == WorkflowTask.workflow_instance_id)
            .where(
                WorkflowInstance.entity_type == entity_type,
                WorkflowInstance.entity_id == entity_id,
                self._theirs(user_id, now),
            )
        )

    async def has_task(
        self, user_id: uuid.UUID, entity_type: str, entity_id: uuid.UUID, now: datetime
    ) -> bool:
        """Whether the user may open any task of the record's approvals, whatever became of it."""
        tasks = self._tasks_about(user_id, entity_type, entity_id, now)
        return bool((await self.session.execute(select(tasks.exists()))).scalar_one())

    async def reviews(
        self, user_id: uuid.UUID, entity_type: str, entity_id: uuid.UUID, now: datetime
    ) -> bool:
        """Whether the user has, or decided, a task of the record's approval in progress."""
        tasks = self._tasks_about(user_id, entity_type, entity_id, now).where(
            WorkflowInstance.status.in_(OPEN_STATUSES),
            WorkflowTask.status.not_in((TaskStatus.SKIPPED, TaskStatus.CANCELLED)),
        )
        return bool((await self.session.execute(select(tasks.exists()))).scalar_one())

    async def acted_on(self, entity_type: str, entity_id: uuid.UUID) -> set[uuid.UUID]:
        """Who took any action in the record's approvals, and on whose behalf."""
        statement = (
            select(WorkflowAction.actor_user_id, WorkflowAction.on_behalf_of_user_id)
            .join(WorkflowInstance, WorkflowInstance.id == WorkflowAction.workflow_instance_id)
            .where(
                WorkflowInstance.organization_id == self.organization_id,
                WorkflowInstance.entity_type == entity_type,
                WorkflowInstance.entity_id == entity_id,
            )
        )
        return {
            user_id
            for row in await self.session.execute(statement)
            for user_id in row
            if user_id is not None
        }

    def _inbox(self, user_id: uuid.UUID, now: datetime) -> Select[WorkflowTask]:
        """Tasks assigned to the user, or to someone whose delegation to them runs now, except
        those of the user's own requests (SoD-01)."""
        return (
            self._tasks()
            .join(WorkflowInstance, WorkflowInstance.id == WorkflowTask.workflow_instance_id)
            .where(
                self._theirs(user_id, now),
                WorkflowInstance.requester_user_id != user_id,
                or_(
                    WorkflowInstance.prepared_by_user_id.is_(None),
                    WorkflowInstance.prepared_by_user_id != user_id,
                ),
            )
        )

    async def inbox(
        self, user_id: uuid.UUID, now: datetime, query: ListQuery
    ) -> Page[WorkflowTask]:
        return await paginate(self.session, self._inbox(user_id, now), query)

    async def pending_count(self, user_id: uuid.UUID, now: datetime) -> int:
        """How many tasks of the inbox wait for a decision."""
        waiting = self._inbox(user_id, now).where(WorkflowTask.status == TaskStatus.PENDING)
        statement = select(func.count()).select_from(waiting.subquery())
        return (await self.session.execute(statement)).scalar_one()

    async def unassigned(self, query: ListQuery) -> Page[WorkflowTask]:
        statement = self._tasks().where(
            WorkflowTask.status == TaskStatus.PENDING, WorkflowTask.assignee_user_id.is_(None)
        )
        return await paginate(self.session, statement, query)

    async def acts_for(
        self,
        user_id: uuid.UUID,
        assignee_id: uuid.UUID,
        now: datetime,
        request_type_id: uuid.UUID | None,
    ) -> bool:
        """Whether a delegation from the assignee to the user covers a request of this type now."""
        delegators = delegators_of(self.organization_id, user_id, now, request_type_id)
        statement = select(
            delegators.where(ApprovalDelegation.delegator_user_id == assignee_id).exists()
        )
        return bool((await self.session.execute(statement)).scalar_one())

    async def delegates_of(
        self, assignee_id: uuid.UUID, now: datetime, request_type_id: uuid.UUID | None
    ) -> list[uuid.UUID]:
        """Who may act on the assignee's tasks of a request of this type now."""
        statement = (
            select(ApprovalDelegation.delegate_user_id)
            .where(
                ApprovalDelegation.organization_id == self.organization_id,
                ApprovalDelegation.delegator_user_id == assignee_id,
                covers(now, request_type_id),
            )
            .distinct()
        )
        return list((await self.session.execute(statement)).scalars())

    async def actions(self, instance_id: uuid.UUID) -> list[WorkflowAction]:
        statement = (
            select(WorkflowAction)
            .where(
                WorkflowAction.organization_id == self.organization_id,
                WorkflowAction.workflow_instance_id == instance_id,
            )
            .order_by(WorkflowAction.occurred_at, WorkflowAction.id)
        )
        return list((await self.session.execute(statement)).scalars())

    def add(self, record: WorkflowInstance | WorkflowTask | WorkflowAction) -> None:
        self.session.add(record)
