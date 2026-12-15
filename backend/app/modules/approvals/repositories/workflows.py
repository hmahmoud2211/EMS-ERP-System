"""Queries for workflow definitions, versions, and steps. Repositories never commit (Rule §11)."""

import uuid
from collections.abc import Collection

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.approvals.enums import VersionStatus
from app.modules.approvals.models import WorkflowDefinition, WorkflowStep, WorkflowVersion
from app.shared.services.query import ListQuery, Page, paginate
from app.shared.services.scope import OrgScope


class WorkflowRepository:
    def __init__(self, session: AsyncSession, scope: OrgScope) -> None:
        self.session = session
        self.scope = scope

    def _definitions(self) -> Select[WorkflowDefinition]:
        return select(WorkflowDefinition).where(
            self.scope.where(WorkflowDefinition.organization_id)
        )

    async def page(self, query: ListQuery) -> Page[WorkflowDefinition]:
        return await paginate(self.session, self._definitions(), query)

    async def definition(
        self, definition_id: uuid.UUID, *, lock: bool = False
    ) -> WorkflowDefinition | None:
        statement = self._definitions().where(WorkflowDefinition.id == definition_id)
        if lock:
            statement = statement.with_for_update().execution_options(populate_existing=True)
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def code_taken(self, code: str) -> bool:
        statement = select(self._definitions().where(WorkflowDefinition.code == code).exists())
        return bool((await self.session.execute(statement)).scalar_one())

    def _versions(self) -> Select[WorkflowVersion]:
        return select(WorkflowVersion).where(self.scope.where(WorkflowVersion.organization_id))

    async def versions(self, definition_id: uuid.UUID) -> list[WorkflowVersion]:
        statement = self._versions().where(WorkflowVersion.workflow_definition_id == definition_id)
        rows = await self.session.execute(statement.order_by(WorkflowVersion.version_no.desc()))
        return list(rows.scalars())

    async def version(self, version_id: uuid.UUID, *, lock: bool = False) -> WorkflowVersion | None:
        statement = self._versions().where(WorkflowVersion.id == version_id)
        if lock:
            statement = statement.with_for_update().execution_options(populate_existing=True)
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def version_in(
        self, definition_id: uuid.UUID, status: VersionStatus
    ) -> WorkflowVersion | None:
        """The workflow's draft or published version, if it has one."""
        statement = self._versions().where(
            WorkflowVersion.workflow_definition_id == definition_id,
            WorkflowVersion.status == status,
        )
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def last_version_no(self, definition_id: uuid.UUID) -> int:
        statement = select(func.coalesce(func.max(WorkflowVersion.version_no), 0)).where(
            WorkflowVersion.workflow_definition_id == definition_id
        )
        return int((await self.session.execute(statement)).scalar_one())

    async def steps(self, version_id: uuid.UUID) -> list[WorkflowStep]:
        """The version's steps by stage, in the order they were written."""
        statement = (
            select(WorkflowStep)
            .where(
                self.scope.where(WorkflowStep.organization_id),
                WorkflowStep.workflow_version_id == version_id,
            )
            .order_by(WorkflowStep.step_order, WorkflowStep.id)
        )
        return list((await self.session.execute(statement)).scalars())

    async def steps_by_id(self, step_ids: Collection[uuid.UUID]) -> dict[uuid.UUID, WorkflowStep]:
        if not step_ids:
            return {}
        statement = select(WorkflowStep).where(
            self.scope.where(WorkflowStep.organization_id), WorkflowStep.id.in_(step_ids)
        )
        return {step.id: step for step in (await self.session.execute(statement)).scalars()}

    async def definitions_of_versions(
        self, version_ids: Collection[uuid.UUID]
    ) -> dict[uuid.UUID, WorkflowDefinition]:
        """The workflow of each version, by version id."""
        if not version_ids:
            return {}
        statement = (
            select(WorkflowVersion.id, WorkflowDefinition)
            .join(
                WorkflowDefinition, WorkflowDefinition.id == WorkflowVersion.workflow_definition_id
            )
            .where(
                self.scope.where(WorkflowVersion.organization_id),
                WorkflowVersion.id.in_(version_ids),
            )
        )
        rows = await self.session.execute(statement)
        return {row[0]: row[1] for row in rows}

    async def delete_steps(self, steps: list[WorkflowStep]) -> None:
        for step in steps:
            await self.session.delete(step)
        await self.session.flush()

    def add(self, record: WorkflowDefinition | WorkflowVersion | WorkflowStep) -> None:
        self.session.add(record)
