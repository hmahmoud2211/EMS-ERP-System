"""What an owning module does to its record's approval: submit, resubmit, cancel (D-089).

The module checks that the caller may do it; this checks the workflow and the instance's status.
Everything happens in the module's transaction, and the module commits.
"""

import uuid
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.approvals.enums import INSTANCE, ActionType, InstanceStatus, VersionStatus
from app.modules.approvals.exceptions import ApprovalsError, approvals_error
from app.modules.approvals.models import WorkflowInstance, WorkflowTask
from app.modules.approvals.repositories.instances import InstanceRepository
from app.modules.approvals.repositories.workflows import WorkflowRepository
from app.modules.approvals.services.engine import Engine
from app.modules.approvals.services.snapshot import facts_of
from app.shared.registries import ModuleRegistry
from app.shared.services.approvables import ApprovableType, ApprovalSubject, Outcome
from app.shared.services.locks import lock_for_transaction
from app.shared.services.scope import DataScope, OrgScope


class Submissions:
    def __init__(
        self, session: AsyncSession, registry: ModuleRegistry, now: datetime | None = None
    ) -> None:
        self.session = session
        self.registry = registry
        self.engine = Engine(session, registry, now or datetime.now(UTC))

    def _approvable(self, entity_type: str) -> ApprovableType:
        approvable = self.registry.approvals.types.get(entity_type)
        if approvable is None:
            msg = f"No installed module registered the approvable type {entity_type!r}"
            raise ValueError(msg)
        return approvable

    async def _snapshot(self, instance: WorkflowInstance, subject: ApprovalSubject) -> None:
        provider = self.registry.placement_provider
        placement = None
        if provider is not None:
            placement = await provider.placement(
                self.session, subject.organization_id, subject.requester_user_id
            )
        instance.facts = facts_of(subject, self._approvable(subject.entity_type), placement)
        instance.amount = subject.amount
        instance.currency_code = subject.currency_code
        instance.reference = subject.reference
        instance.prepared_by_user_id = subject.prepared_by_user_id
        instance.request_type_id = subject.request_type_id

    async def _open(
        self, entity_type: str, entity_id: uuid.UUID, organization_id: uuid.UUID
    ) -> tuple[WorkflowInstance, list[WorkflowTask]]:
        repository = InstanceRepository(self.session, organization_id)
        instance = await repository.open_for(entity_type, entity_id, lock=True)
        if instance is None:
            raise approvals_error(ApprovalsError.NOT_SUBMITTED)
        return instance, await repository.tasks(instance.id, lock=True)

    async def submit(
        self, subject: ApprovalSubject, workflow_definition_id: uuid.UUID
    ) -> WorkflowInstance:
        """Starts the record's approval under the workflow's published version."""
        self._approvable(subject.entity_type)
        organization_id = subject.organization_id
        await lock_for_transaction(self.session, "approvals.entity", subject.entity_id)
        instances = InstanceRepository(self.session, organization_id)
        if await instances.open_for(subject.entity_type, subject.entity_id) is not None:
            raise approvals_error(ApprovalsError.ALREADY_SUBMITTED)
        workflows = WorkflowRepository(
            self.session, OrgScope(organization_id, DataScope.ORGANIZATION)
        )
        definition = await workflows.definition(workflow_definition_id)
        if definition is None or not definition.active:
            raise approvals_error(ApprovalsError.WORKFLOW_UNAVAILABLE)
        if definition.entity_type != subject.entity_type:
            raise approvals_error(ApprovalsError.WORKFLOW_ENTITY_MISMATCH)
        version = await workflows.version_in(definition.id, VersionStatus.PUBLISHED)
        if version is None:
            raise approvals_error(ApprovalsError.WORKFLOW_UNAVAILABLE)
        instance = WorkflowInstance(
            id=uuid.uuid7(),
            organization_id=organization_id,
            workflow_version_id=version.id,
            entity_type=subject.entity_type,
            entity_id=subject.entity_id,
            requester_user_id=subject.requester_user_id,
            status=InstanceStatus.IN_REVIEW,
            submitted_at=self.engine.now,
        )
        await self._snapshot(instance, subject)
        instances.add(instance)
        await self.session.flush()
        requester = subject.requester_user_id
        self.engine.record(instance, ActionType.SUBMIT, requester)
        await self.engine.hook(instance, Outcome.SUBMITTED, requester, None)
        await self.engine.advance(instance, [], requester)
        await self.session.flush()
        return instance

    async def resubmit(self, subject: ApprovalSubject, actor: uuid.UUID) -> WorkflowInstance:
        """Sends a returned record back into review, from the first stage, under the same version,
        with its new snapshot."""
        instance, tasks = await self._open(
            subject.entity_type, subject.entity_id, subject.organization_id
        )
        instance.status = INSTANCE.target("resubmit", instance.status)
        await self._snapshot(instance, subject)
        instance.submitted_at = self.engine.now
        self.engine.record(instance, ActionType.RESUBMIT, actor)
        await self.engine.hook(instance, Outcome.SUBMITTED, actor, None)
        await self.engine.advance(instance, tasks, actor)
        await self.session.flush()
        return instance

    async def cancel(
        self,
        entity_type: str,
        entity_id: uuid.UUID,
        organization_id: uuid.UUID,
        actor: uuid.UUID,
        comment: str | None = None,
    ) -> WorkflowInstance:
        """Withdraws the record: once returned, or in review if its workflow allows it."""
        instance, tasks = await self._open(entity_type, entity_id, organization_id)
        if instance.status == InstanceStatus.IN_REVIEW:
            scope = OrgScope(organization_id, DataScope.ORGANIZATION)
            definitions = await WorkflowRepository(self.session, scope).definitions_of_versions(
                [instance.workflow_version_id]
            )
            if not definitions[instance.workflow_version_id].cancellable_in_review:
                raise approvals_error(ApprovalsError.CANCEL_IN_REVIEW_FORBIDDEN)
        self.engine.record(instance, ActionType.CANCEL, actor, comment=comment)
        await self.engine.close(instance, tasks, "cancel", actor, comment)
        await self.session.flush()
        return instance
