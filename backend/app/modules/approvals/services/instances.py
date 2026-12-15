"""Reading approvals: one's own, and oversight (PERMISSIONS §3, D-089, D-096).

The requester, whoever prepared the record, and its approvers read an approval with its whole
history: who it waits for, and why it was returned. They need no permission for it.

`approvals.requests.view`, scoped by the requester, is for the others, and for the list. An
organization-wide grant sees every instance of the organization. A narrower one sees those whose
requester is in its reach: their own (`own`), their team, department, or branch.
"""

import uuid
from datetime import UTC, datetime

from sqlalchemy import ColumnElement, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import AccessContext, Caller
from app.modules.approvals import permissions
from app.modules.approvals.models import WorkflowInstance
from app.modules.approvals.repositories.instances import InstanceRepository
from app.modules.approvals.schemas.instances import InstanceRead, InstanceSummary
from app.modules.approvals.services.oversight import overseen
from app.modules.approvals.services.views import Views
from app.shared.registries import ModuleRegistry
from app.shared.services.query import ListQuery, Page
from app.shared.services.records import found, record_scope
from app.shared.services.scope import OrgScope


class InstanceService:
    def __init__(self, session: AsyncSession, organization_id: uuid.UUID, registry: ModuleRegistry):
        self.registry = registry
        self.repository = InstanceRepository(session, organization_id)
        self.views = Views(session, organization_id)

    async def page(
        self, access: AccessContext, query: ListQuery
    ) -> tuple[Page[WorkflowInstance], list[InstanceSummary]]:
        page = await self.repository.page(overseen(record_scope(access), self.registry), query)
        summaries = await self.views.summaries(page.items)
        return page, [summaries[instance.id] for instance in page.items]

    async def _visible(self, caller: Caller) -> ColumnElement[bool] | None:
        """The approvals the caller may read; None for every one of the organization's."""
        involved = self.repository.involving(caller.principal.user_id, datetime.now(UTC))
        grant = await caller.grant_for(permissions.REQUESTS_VIEW)
        if grant is None:
            return involved
        scope = OrgScope(caller.organization_id, grant.scope, grant.reach)
        others = overseen(scope, self.registry)
        return None if others is None else or_(involved, others)

    async def get(self, caller: Caller, instance_id: uuid.UUID) -> InstanceRead:
        visible = await self._visible(caller)
        instance = found(await self.repository.visible_instance(instance_id, visible))
        return await self.views.instance(instance)
