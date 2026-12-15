"""Builds the read models of tasks and instances, with a fixed number of queries per page."""

import uuid
from collections.abc import Collection, Iterable, Mapping

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.approvals.enums import ActionType, InstanceStatus, TaskStatus
from app.modules.approvals.models import (
    WorkflowAction,
    WorkflowInstance,
    WorkflowStep,
    WorkflowTask,
)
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

    async def _people(self, ids: Iterable[uuid.UUID | None]) -> dict[uuid.UUID, UserSummary]:
        return await user_summaries(self.session, {each for each in ids if each is not None})

    async def summaries(
        self, instances: Collection[WorkflowInstance]
    ) -> dict[uuid.UUID, InstanceSummary]:
        definitions = await self.workflows.definitions_of_versions(
            {instance.workflow_version_id for instance in instances}
        )
        people = await self._people(instance.requester_user_id for instance in instances)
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
                cancellable_in_review=definitions[
                    instance.workflow_version_id
                ].cancellable_in_review,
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
        people = await self._people(
            person
            for task in tasks
            for person in (task.assignee_user_id, task.delegated_from_user_id)
        )
        return {task.id: _summary(task, steps[task.workflow_step_id], people) for task in tasks}

    async def task_items(
        self, tasks: list[WorkflowTask], on_behalf_of: Mapping[uuid.UUID, uuid.UUID | None]
    ) -> list[TaskListItem]:
        """`on_behalf_of` maps a task to the assignee the caller acts for, if not themselves."""
        instances = await self.instances.instances_by_id({t.workflow_instance_id for t in tasks})
        summaries = await self.summaries(list(instances.values()))
        tasks_read = await self._task_summaries(tasks)
        people = await self._people(on_behalf_of.values())
        return [
            TaskListItem(
                **tasks_read[task.id].model_dump(),
                on_behalf_of=_person(people, on_behalf_of.get(task.id)),
                instance=summaries[task.workflow_instance_id],
            )
            for task in tasks
        ]

    async def task(self, task: WorkflowTask, on_behalf_of: uuid.UUID | None) -> TaskRead:
        [item] = await self.task_items([task], {task.id: on_behalf_of})
        instance = await self.instances.instance(task.workflow_instance_id)
        return TaskRead(
            **item.model_dump(),
            actions=await self._actions(task.workflow_instance_id),
            generic_request=await self.requests.detail_for(instance) if instance else None,
        )

    async def _actions(self, instance_id: uuid.UUID) -> list[ActionRead]:
        actions = await self.instances.actions(instance_id)
        people = await self._people(
            person
            for action in actions
            for person in (action.actor_user_id, action.on_behalf_of_user_id, action.target_user_id)
        )
        return [_action(action, people) for action in actions]

    async def instance(self, instance: WorkflowInstance) -> InstanceRead:
        [summary] = (await self.summaries([instance])).values()
        tasks = await self.instances.tasks(instance.id)
        tasks_read = await self._task_summaries(tasks)
        return InstanceRead(
            **summary.model_dump(),
            tasks=[tasks_read[task.id] for task in tasks],
            actions=await self._actions(instance.id),
            generic_request=await self.requests.detail_for(instance),
        )


def _person(
    people: Mapping[uuid.UUID, UserSummary], user_id: uuid.UUID | None
) -> UserSummary | None:
    return people.get(user_id) if user_id is not None else None


def _action(action: WorkflowAction, people: Mapping[uuid.UUID, UserSummary]) -> ActionRead:
    return ActionRead(
        id=action.id,
        action=ActionType(action.action),
        workflow_task_id=action.workflow_task_id,
        actor=_person(people, action.actor_user_id),
        on_behalf_of=_person(people, action.on_behalf_of_user_id),
        target=_person(people, action.target_user_id),
        comment=action.comment,
        occurred_at=action.occurred_at,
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
        assignee=_person(people, task.assignee_user_id),
        delegated_from=_person(people, task.delegated_from_user_id),
        due_at=task.due_at,
        acted_at=task.acted_at,
        escalated_at=task.escalated_at,
    )
