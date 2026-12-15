"""Oversight of approvals: `approvals.requests.view`, scoped by the requester (PERMISSIONS §3).

An organization-wide grant sees every instance of the organization. A narrower one sees those
whose requester is in its reach: their own (`own`), their team, department, or branch.
"""

import uuid

from sqlalchemy import ColumnElement, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import AccessContext
from app.modules.approvals.models import WorkflowInstance
from app.modules.approvals.repositories.instances import InstanceRepository
from app.modules.approvals.schemas.instances import InstanceRead, InstanceSummary
from app.modules.approvals.services.views import Views
from app.shared.registries import ModuleRegistry
from app.shared.services.query import ListQuery, Page
from app.shared.services.records import found, record_scope


class InstanceService:
    def __init__(self, session: AsyncSession, access: AccessContext, registry: ModuleRegistry):
        scope = record_scope(access)
        self.repository = InstanceRepository(session, access.organization_id)
        self.views = Views(session, access.organization_id)
        self.visible: ColumnElement[bool] | None = None
        reach = scope.narrow_reach
        if reach is not None:
            requester = WorkflowInstance.requester_user_id
            within = [reach.among_users(requester)]
            placements = registry.placement_provider
            if placements is not None:
                within.append(requester.in_(placements.user_ids(scope.organization_id, reach)))
            self.visible = or_(*within)

    async def page(self, query: ListQuery) -> tuple[Page[WorkflowInstance], list[InstanceSummary]]:
        page = await self.repository.page(self.visible, query)
        summaries = await self.views.summaries(page.items)
        return page, [summaries[instance.id] for instance in page.items]

    async def get(self, instance_id: uuid.UUID) -> InstanceRead:
        instance = found(await self.repository.visible_instance(instance_id, self.visible))
        return await self.views.instance(instance)
