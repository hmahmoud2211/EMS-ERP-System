"""Workflow versions: a draft is edited, then published and frozen (ARCHITECTURE §10, D-089).

Publishing retires the previous published version. Instances already started stay on the version
they were pinned to, so a change never moves a request that is in review.

A version has a step. Only what an organization asks for with forms of its own, such as IT support,
may need nobody's approval, and whoever publishes such a version says so (D-111).
"""

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import AccessContext
from app.modules.approvals.enums import VersionStatus
from app.modules.approvals.exceptions import ApprovalsError, approvals_error
from app.modules.approvals.models import GENERIC_REQUEST, WorkflowStep, WorkflowVersion
from app.modules.approvals.schemas.conditions import stored
from app.modules.approvals.schemas.workflows import StepsReplace, StepWrite
from app.modules.approvals.services.step_checks import StepChecker
from app.modules.approvals.services.workflows import WorkflowService
from app.shared.registries import ModuleRegistry
from app.shared.services.records import found

_COPIED = (
    "step_order",
    "parallel_mode",
    "name_en",
    "name_ar",
    "resolver_type",
    "resolver_config",
    "condition",
    "sla_hours",
    "escalation_action",
)


class VersionService:
    def __init__(self, session: AsyncSession, access: AccessContext, registry: ModuleRegistry):
        self.session = session
        self.access = access
        self.registry = registry
        self.workflows = WorkflowService(session, access, registry)
        self.repository = self.workflows.repository

    async def versions_of(self, definition_id: uuid.UUID) -> list[WorkflowVersion]:
        await self.workflows.get(definition_id)
        return await self.repository.versions(definition_id)

    async def get(
        self, version_id: uuid.UUID, *, lock: bool = False
    ) -> tuple[WorkflowVersion, list[WorkflowStep]]:
        version = found(await self.repository.version(version_id, lock=lock))
        return version, await self.repository.steps(version.id)

    async def _draft(self, version_id: uuid.UUID) -> tuple[WorkflowVersion, list[WorkflowStep]]:
        """The version, locked with its workflow; `409` unless it is a draft."""
        version = found(await self.repository.version(version_id))
        await self.workflows.get(version.workflow_definition_id, lock=True)
        version, steps = await self.get(version_id, lock=True)
        if version.status != VersionStatus.DRAFT:
            raise approvals_error(ApprovalsError.VERSION_NOT_DRAFT)
        return version, steps

    def _step(self, version: WorkflowVersion, values: dict[str, Any]) -> WorkflowStep:
        return WorkflowStep(
            organization_id=version.organization_id, workflow_version_id=version.id, **values
        )

    async def create_draft(self, definition_id: uuid.UUID) -> WorkflowVersion:
        """A new draft, with a copy of the published version's steps if there is one."""
        await self.workflows.get(definition_id, lock=True)
        if await self.repository.version_in(definition_id, VersionStatus.DRAFT) is not None:
            raise approvals_error(ApprovalsError.DRAFT_EXISTS)
        draft = WorkflowVersion(
            id=uuid.uuid7(),
            organization_id=self.access.organization_id,
            workflow_definition_id=definition_id,
            version_no=await self.repository.last_version_no(definition_id) + 1,
            status=VersionStatus.DRAFT,
        )
        self.repository.add(draft)
        await self.session.flush()
        published = await self.repository.version_in(definition_id, VersionStatus.PUBLISHED)
        if published is not None:
            for step in await self.repository.steps(published.id):
                values = {name: getattr(step, name) for name in _COPIED}
                self.repository.add(self._step(draft, values))
        await self.session.commit()
        return draft

    async def replace_steps(
        self, version_id: uuid.UUID, payload: StepsReplace
    ) -> tuple[WorkflowVersion, list[WorkflowStep]]:
        version, old_steps = await self._draft(version_id)
        definition = await self.workflows.get(version.workflow_definition_id)
        checker = StepChecker(self.session, self.registry, definition)
        configs = await checker.check(payload.steps)
        await self.repository.delete_steps(old_steps)
        for step, config in zip(payload.steps, configs, strict=True):
            self.repository.add(self._step(version, self._values(step, config)))
        await self.session.commit()
        return await self.get(version_id)

    def _values(self, step: StepWrite, config: dict[str, Any]) -> dict[str, Any]:
        values = step.model_dump(exclude={"condition", "resolver_config"})
        values["resolver_config"] = config
        values["condition"] = None if step.condition is None else stored(step.condition)
        return values

    async def publish(
        self, version_id: uuid.UUID, *, without_approval: bool = False
    ) -> tuple[WorkflowVersion, list[WorkflowStep]]:
        version, steps = await self._draft(version_id)
        definition = await self.workflows.get(version.workflow_definition_id)
        if not steps and not (without_approval and definition.entity_type == GENERIC_REQUEST):
            raise approvals_error(ApprovalsError.VERSION_EMPTY)
        definition_id = definition.id
        current = await self.repository.version_in(definition_id, VersionStatus.PUBLISHED)
        if current is not None:
            current.status = VersionStatus.RETIRED
            await self.session.flush()
        principal = self.access.principal
        version.status = VersionStatus.PUBLISHED
        version.published_at = datetime.now(UTC)
        version.published_by_id = principal.user_id
        await self.session.commit()
        return await self.get(version_id)
