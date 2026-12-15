"""Builds the read models of tasks and instances, with a fixed number of queries per page."""

import uuid
from collections.abc import Collection, Mapping

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.approvals.enums import InstanceStatus, TaskStatus
from app.modules.approvals.models import WorkflowInstance, WorkflowStep, WorkflowTask
from app.modules.approvals.repositories.instances import InstanceRepository
from app.modules.approvals.repositories.workflows import WorkflowRepository
from app.modules.approvals.schemas.instances import (
    ActionRead,
    InstanceRead,
    InstanceSummary,
    TaskListItem,
    TaskRead,
    TaskSummary,
)
from app.modules.approvals.services.request_views import RequestViews
from app.modules.users.interface import UserSummary, user_summaries
from app.shared.schemas.money import money
from app.shared.services.scope import DataScope, OrgScope


class Views:
    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        self.session = session
        self.instances = InstanceRepository(session, organization_id)
        self.requests = RequestViews(session, organization_id)
        self.workflows = WorkflowRepository(
            session, OrgScope(organization_id, DataScope.ORGANIZATION)
        )

    async def summaries(
        self, instances: Collection[WorkflowInstance]
    ) -> dict[uuid.UUID, InstanceSummary]:
        definitions = await self.workflows.definitions_of_versions(
            {instance.workflow_version_id for instance in instances}
        )
        people = await user_summaries(
            self.session, {instance.requester_user_id for instance in instances}
        )
        return {
            instance.id: InstanceSummary(
                id=instance.id,
                workflow_definition_id=definitions[instance.workflow_version_id].id,
                workflow_name_en=definitions[instance.workflow_version_id].name_en,
                workflow_name_ar=definitions[instance.workflow_version_id].name_ar,
                workflow_version_id=instance.workflow_version_id,
                entity_type=instance.entity_type,
                entity_id=instance.entity_id,
                reference=instance.reference,
                status=InstanceStatus(instance.status),
                requester=people.get(instance.requester_user_id),
                prepared_by_user_id=instance.prepared_by_user_id,
                current_step_order=instance.current_step_order,
                amount=money(instance.amount, instance.currency_code),
                submitted_at=instance.submitted_at,
                completed_at=instance.completed_at,
            )
            for instance in instances
        }

    async def _task_summaries(
        self, tasks: Collection[WorkflowTask]
    ) -> dict[uuid.UUID, TaskSummary]:
        steps = await self.workflows.steps_by_id({task.workflow_step_id for task in tasks})
        assignees = {task.assignee_user_id for task in tasks if task.assignee_user_id}
        people = await user_summaries(self.session, assignees)
        return {task.id: _summary(task, steps[task.workflow_step_id], people) for task in tasks}

    async def task_items(
        self, tasks: list[WorkflowTask], on_behalf_of: Mapping[uuid.UUID, uuid.UUID | None]
    ) -> list[TaskListItem]:
        """`on_behalf_of` maps a task to the assignee the caller acts for, if not themselves."""
        instances = await self.instances.instances_by_id({t.workflow_instance_id for t in tasks})
        summaries = await self.summaries(list(instances.values()))
        tasks_read = await self._task_summaries(tasks)
        return [
            TaskListItem(
                **tasks_read[task.id].model_dump(),
                on_behalf_of_user_id=on_behalf_of.get(task.id),
                instance=summaries[task.workflow_instance_id],
            )
            for task in tasks
        ]

    async def task(self, task: WorkflowTask, on_behalf_of: uuid.UUID | None) -> TaskRead:
        [item] = await self.task_items([task], {task.id: on_behalf_of})
        actions = await self.instances.actions(task.workflow_instance_id)
        instance = await self.instances.instance(task.workflow_instance_id)
        return TaskRead(
            **item.model_dump(),
            actions=[ActionRead.model_validate(a) for a in actions],
            generic_request=await self.requests.detail_for(instance) if instance else None,
        )

    async def instance(self, instance: WorkflowInstance) -> InstanceRead:
        [summary] = (await self.summaries([instance])).values()
        tasks = await self.instances.tasks(instance.id)
        tasks_read = await self._task_summaries(tasks)
        actions = await self.instances.actions(instance.id)
        return InstanceRead(
            **summary.model_dump(),
            tasks=[tasks_read[task.id] for task in tasks],
            actions=[ActionRead.model_validate(action) for action in actions],
            generic_request=await self.requests.detail_for(instance),
        )


def _summary(
    task: WorkflowTask, step: WorkflowStep, people: Mapping[uuid.UUID, UserSummary]
) -> TaskSummary:
    return TaskSummary(
        id=task.id,
        status=TaskStatus(task.status),
        workflow_step_id=task.workflow_step_id,
        step_order=step.step_order,
        step_name_en=step.name_en,
        step_name_ar=step.name_ar,
        assignee=people.get(task.assignee_user_id) if task.assignee_user_id else None,
        delegated_from_user_id=task.delegated_from_user_id,
        due_at=task.due_at,
        acted_at=task.acted_at,
        escalated_at=task.escalated_at,
    )
