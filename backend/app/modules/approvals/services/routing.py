"""Who may approve a step (ARCHITECTURE §10, D-089).

A step's resolver proposes accounts; only eligible ones get a task. Eligible means an active
internal account that belongs to the organization and is neither the requester nor the preparer
(SoD-01). The same rule applies when a task is delegated, reassigned, or escalated.
"""

import uuid
from collections.abc import Collection
from typing import Any

from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.approvals.models import WorkflowInstance, WorkflowStep
from app.modules.users.interface import active_internal_user_ids
from app.shared.registries import ModuleRegistry
from app.shared.services.approvers import ResolutionContext
from app.shared.services.membership import Memberships


def excluded(instance: WorkflowInstance) -> frozenset[uuid.UUID]:
    """The requester and the preparer: they never approve the record (SoD-01)."""
    people = {instance.requester_user_id, instance.prepared_by_user_id}
    return frozenset(person for person in people if person is not None)


class Router:
    def __init__(self, session: AsyncSession, registry: ModuleRegistry) -> None:
        self.session = session
        self.registry = registry
        self.memberships = Memberships(
            tuple(registry.membership_queries), registry.placement_provider
        )

    async def context(self, instance: WorkflowInstance) -> ResolutionContext:
        provider = self.registry.placement_provider
        placement = None
        if provider is not None:
            placement = await provider.placement(
                self.session, instance.organization_id, instance.requester_user_id
            )
        return ResolutionContext(
            organization_id=instance.organization_id,
            requester_user_id=instance.requester_user_id,
            entity_type=instance.entity_type,
            entity_id=instance.entity_id,
            placement=placement,
            excluded_user_ids=excluded(instance),
        )

    async def staff(
        self, organization_id: uuid.UUID, candidates: Collection[uuid.UUID]
    ) -> list[uuid.UUID]:
        """The candidates with an active internal account in the organization, in their order,
        without repeats."""
        wanted = list(dict.fromkeys(candidates))
        active = await active_internal_user_ids(self.session, wanted)
        members = await self.memberships.members_among(self.session, organization_id, active)
        return [person for person in wanted if person in members]

    async def eligible(
        self, instance: WorkflowInstance, candidates: Collection[uuid.UUID]
    ) -> list[uuid.UUID]:
        """The candidates who may approve the instance."""
        others = [person for person in candidates if person not in excluded(instance)]
        return await self.staff(instance.organization_id, others)

    async def approvers(
        self, instance: WorkflowInstance, step: WorkflowStep, context: ResolutionContext
    ) -> list[uuid.UUID]:
        """The eligible approvers of the step. A resolver that is no longer installed, or whose
        stored configuration no longer validates, finds nobody, and an administrator assigns the
        task."""
        resolver = self.registry.approvals.resolvers.get(step.resolver_type)
        if resolver is None:
            return []
        try:
            config: Any = resolver.config.model_validate(step.resolver_config)
        except ValidationError:
            return []
        proposed = await resolver.resolve(self.session, context, config)
        return await self.eligible(instance, proposed)
