"""Everything a user may do in one organization, for the bootstrap (MODULE_REGISTRY §1, D-074).

It follows the resolver's rules exactly (`add_grants`, `GrantBuilder`), for every permission at
once: two queries for the grants, and the placement and reach lookups shared between them. The app
uses the result to build its navigation; every route still checks its own permission.
"""

import uuid
from dataclasses import dataclass, field

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.access.repositories.grants import (
    all_assigned_grants,
    employee_grants,
    group_wide_holder,
    organization_exists,
)
from app.modules.access.services.reach import Anchors, GrantBuilder
from app.modules.access.services.resolver import add_grants, mfa_missing
from app.shared.registries import ModuleRegistry
from app.shared.services.membership import Memberships
from app.shared.services.scope import DataScope


@dataclass(frozen=True)
class EffectiveAccess:
    """Permission codes with their data scopes. While the user must turn MFA on first, nothing is
    granted."""

    permissions: dict[str, DataScope] = field(default_factory=dict)
    mfa_enrollment_required: bool = False


async def effective_access(
    session: AsyncSession, registry: ModuleRegistry, user_id: uuid.UUID, organization_id: uuid.UUID
) -> EffectiveAccess:
    grants = await all_assigned_grants(session, user_id)
    placements = registry.placement_provider
    placement = None
    if placements is not None:
        placement = await placements.placement(session, organization_id, user_id)
    template = await employee_grants(session) if placement is not None else None
    roles_require_mfa = grants.requires_mfa or (template is not None and template.requires_mfa)
    if await mfa_missing(
        session, registry, user_id, organization_id, required_by_roles=roles_require_mfa
    ):
        return EffectiveAccess(mfa_enrollment_required=True)
    member = placement is not None or organization_id in grants.organization_ids
    # As in the resolver: a group-wide grant from elsewhere still needs the organization to exist.
    if not member and not await organization_exists(session, organization_id):
        return EffectiveAccess()

    anchors = Anchors(
        session,
        organization_id,
        user_id,
        placement,
        placements,
        project_reach=registry.project_reach,
    )
    template_scopes = template.scopes if template is not None else {}
    permissions: dict[str, DataScope] = {}
    for code in sorted(grants.by_permission.keys() | template_scopes.keys()):
        builder = GrantBuilder(anchors)
        assigned = grants.by_permission.get(code, [])
        await add_grants(builder, organization_id, assigned, template_scopes.get(code))
        grant = builder.grant(code)
        if grant is not None:
            permissions[code] = grant.scope
    return EffectiveAccess(permissions)


async def acting_organization_ids(
    session: AsyncSession, memberships: Memberships, user_id: uuid.UUID
) -> frozenset[uuid.UUID] | None:
    """The organizations the user can act in: those they belong to, or every one (None) for a
    holder of a group-wide grant."""
    if await group_wide_holder(session, user_id):
        return None
    return await memberships.organizations_of(session, user_id)
