"""The approver's side: the inbox, a task, and the decisions on it (ARCHITECTURE §10, D-089).

A user may see and act on a task assigned to them, or to someone whose delegation to them runs now:
they then act on that person's behalf, and both are recorded. Anyone else gets `404`, so the inbox
reveals nothing about other people's tasks. Neither the requester nor the preparer may decide, even
through a delegation (`403 self_approval_forbidden`, SoD-01).
"""

import uuid
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, ErrorCode
from app.core.permissions import AccessContext
from app.modules.approvals.enums import ActionType, TaskStatus
from app.modules.approvals.models import WorkflowInstance, WorkflowTask
from app.modules.approvals.repositories.instances import InstanceRepository
from app.modules.approvals.schemas.instances import TaskListItem, TaskRead
from app.modules.approvals.services.engine import Engine
from app.modules.approvals.services.handover import hand_over
from app.modules.approvals.services.routing import excluded
from app.modules.approvals.services.views import Views
from app.shared.registries import ModuleRegistry
from app.shared.services.query import ListQuery, Page
from app.shared.services.records import found, organization_wide_scope

DECISIONS = (ActionType.APPROVE, ActionType.REJECT, ActionType.RETURN)


class TaskService:
    def __init__(self, session: AsyncSession, access: AccessContext, registry: ModuleRegistry):
        self.session = session
        self.access = access
        self.registry = registry
        self.user_id = access.principal.user_id
        self.repository = InstanceRepository(session, access.organization_id)
        self.views = Views(session, access.organization_id)
        self.now = datetime.now(UTC)

    async def _acts_for(self, task: WorkflowTask, instance: WorkflowInstance) -> uuid.UUID | None:
        """The assignee the caller acts for: None for their own task; `404` if they can't act."""
        assignee = task.assignee_user_id
        if assignee == self.user_id:
            return None
        if assignee is not None and await self.repository.acts_for(
            self.user_id, assignee, self.now, instance.request_type_id
        ):
            return assignee
        raise AppError(ErrorCode.NOT_FOUND)

    async def inbox(self, query: ListQuery) -> tuple[Page[WorkflowTask], list[TaskListItem]]:
        page = await self.repository.inbox(self.user_id, self.now, query)
        on_behalf_of = {
            task.id: None if task.assignee_user_id == self.user_id else task.assignee_user_id
            for task in page.items
        }
        return page, await self.views.task_items(page.items, on_behalf_of)

    async def pending(self) -> int:
        return await self.repository.pending_count(self.user_id, self.now)

    async def unassigned(self, query: ListQuery) -> tuple[Page[WorkflowTask], list[TaskListItem]]:
        organization_wide_scope(self.access)
        page = await self.repository.unassigned(query)
        return page, await self.views.task_items(page.items, {})

    async def get(self, task_id: uuid.UUID) -> TaskRead:
        task = found(await self.repository.task(task_id))
        instance = found(await self.repository.instance(task.workflow_instance_id))
        return await self.views.task(task, await self._acts_for(task, instance))

    async def _locked(
        self, task_id: uuid.UUID
    ) -> tuple[WorkflowInstance, list[WorkflowTask], WorkflowTask]:
        task = found(await self.repository.task(task_id))
        instance = found(await self.repository.instance(task.workflow_instance_id, lock=True))
        tasks = await self.repository.tasks(instance.id, lock=True)
        return instance, tasks, next(each for each in tasks if each.id == task_id)

    async def act(
        self,
        task_id: uuid.UUID,
        action: ActionType,
        comment: str | None,
        target: uuid.UUID | None = None,
    ) -> TaskRead:
        """Approve, reject, return, delegate, or comment, as the assignee or their delegate."""
        instance, tasks, task = await self._locked(task_id)
        on_behalf_of = await self._acts_for(task, instance)
        if self.user_id in excluded(instance):
            raise AppError(ErrorCode.SELF_APPROVAL_FORBIDDEN)
        engine = Engine(self.session, self.registry, self.now)
        if action in DECISIONS:
            await engine.decide(
                instance,
                tasks,
                task,
                action,
                actor=self.user_id,
                on_behalf_of=on_behalf_of,
                comment=comment,
            )
        elif action is ActionType.DELEGATE and target is not None:
            await hand_over(
                engine,
                instance,
                tasks,
                task,
                target=target,
                action=action,
                actor=self.user_id,
                on_behalf_of=on_behalf_of,
                comment=comment,
            )
        else:
            if task.status != TaskStatus.PENDING:
                raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
            engine.record(
                instance,
                ActionType.COMMENT,
                self.user_id,
                task=task,
                on_behalf_of=on_behalf_of,
                comment=comment,
            )
        await self.session.commit()
        return await self.views.task(task, on_behalf_of)

    async def reassign(
        self, task_id: uuid.UUID, target: uuid.UUID, comment: str | None
    ) -> TaskRead:
        """An administrator gives a pending task, assigned or not, to an eligible approver."""
        organization_wide_scope(self.access)
        instance, tasks, task = await self._locked(task_id)
        engine = Engine(self.session, self.registry, self.now)
        await hand_over(
            engine,
            instance,
            tasks,
            task,
            target=target,
            action=ActionType.REASSIGN,
            actor=self.user_id,
            comment=comment,
        )
        await self.session.commit()
        return await self.views.task(task, None)
