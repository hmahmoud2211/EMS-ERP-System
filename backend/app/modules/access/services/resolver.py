"""The permission resolver that `access` registers with the kernel (PERMISSIONS §1, D-072).

For one permission in the active organization it collects:

- the user's live assignments there, each narrowed by its branch or department;
- live assignments elsewhere whose role grants it at `all` scope, which reach every organization;
- the group-wide `employee` role, which every employee of the organization holds implicitly.

The grant is their union (`GrantBuilder`). A user who holds any role that requires MFA, or who acts
in an organization whose policy requires it (D-074), is refused every permission with `403
mfa_enrollment_required` until they turn MFA on; self-service routes keep working (SECURITY §3.7).
"""

import uuid
from collections.abc import Iterable

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, ErrorCode
from app.core.permissions import Grant
from app.core.security import Principal
from app.modules.access.enums import AssignmentScope
from app.modules.access.repositories.grants import (
    AssignedGrant,
    assigned_grants,
    employee_grant,
    mfa_enabled,
    organization_exists,
)
from app.modules.access.services.reach import Anchors, GrantBuilder
from app.shared.registries import ModuleRegistry
from app.shared.services.scope import DataScope


async def mfa_missing(
    session: AsyncSession,
    registry: ModuleRegistry,
    user_id: uuid.UUID,
    organization_id: uuid.UUID,
    *,
    required_by_roles: bool,
) -> bool:
    """Whether a role or the organization's policy requires MFA that the user hasn't turned on."""
    required = required_by_roles
    policies = registry.security_policies
    if not required and policies is not None:
        required = await policies.organization_requires_mfa(session, organization_id)
    return required and not await mfa_enabled(session, user_id)


async def add_grants(
    builder: GrantBuilder,
    organization_id: uuid.UUID,
    assigned: Iterable[AssignedGrant],
    template: DataScope | None,
) -> None:
    """One permission's grants in the organization: its assignments there, `all` grants from
    elsewhere, and the `employee` template's."""
    for grant in assigned:
        if grant.organization_id == organization_id:
            if grant.data_scope is not None:
                await builder.add(grant.data_scope, grant.scope_type, grant.scope_id)
        elif grant.data_scope is DataScope.ALL and grant.scope_type is AssignmentScope.ORGANIZATION:
            await builder.add(DataScope.ALL, AssignmentScope.ORGANIZATION, None)
    if template is not None:
        await builder.add(template, AssignmentScope.ORGANIZATION, None)


class AccessResolver:
    def __init__(self, registry: ModuleRegistry) -> None:
        # Read at call time: `employees` registers its placement provider after `access`.
        self.registry = registry

    async def __call__(
        self,
        session: AsyncSession,
        principal: Principal,
        organization_id: uuid.UUID,
        permission: str,
    ) -> Grant | None:
        user_id = principal.user_id
        assigned = await assigned_grants(session, user_id, permission)
        placements = self.registry.placement_provider
        placement = None
        if placements is not None:
            placement = await placements.placement(session, organization_id, user_id)
        template = await employee_grant(session, permission) if placement is not None else None

        roles_require_mfa = any(grant.requires_mfa for grant in assigned) or (
            template is not None and template.requires_mfa
        )
        if await mfa_missing(
            session, self.registry, user_id, organization_id, required_by_roles=roles_require_mfa
        ):
            raise AppError(ErrorCode.MFA_ENROLLMENT_REQUIRED)

        anchors = Anchors(
            session,
            organization_id,
            user_id,
            placement,
            placements,
            project_reach=self.registry.project_reach,
        )
        builder = GrantBuilder(anchors)
        template_scope = template.data_scope if template is not None else None
        await add_grants(builder, organization_id, assigned, template_scope)
        member = placement is not None or any(
            grant.organization_id == organization_id for grant in assigned
        )
        # A group-wide grant from elsewhere still needs the organization to exist.
        if not member and not await organization_exists(session, organization_id):
            return None
        return builder.grant(permission)
