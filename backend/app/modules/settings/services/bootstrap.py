"""Assembles `GET /me/bootstrap` (MODULE_REGISTRY §1, D-074).

The organizations are those the user belongs to, or every active one for a holder of a group-wide
grant. The active one is the requested organization, which must be among them, or the first. The app
builds its navigation from the rest; the API still checks every call.
"""

import uuid

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, ErrorCode
from app.core.request_context import organization_id_var
from app.core.security import Principal
from app.modules.access.interface import EffectiveAccess, acting_organization_ids, effective_access
from app.modules.organizations.interface import OrganizationSummary, active_organizations
from app.modules.settings.schemas.bootstrap import BootstrapRead
from app.modules.settings.schemas.branding import BrandingRead
from app.modules.settings.services.branding import branding_of
from app.modules.users.interface import get_profile
from app.shared.registries import get_registry
from app.shared.services.configuration import get_configuration
from app.shared.services.membership import get_memberships
from app.shared.services.records import found


def _active(
    organizations: list[OrganizationSummary], requested: uuid.UUID | None
) -> uuid.UUID | None:
    ids = [organization.id for organization in organizations]
    if requested is None:
        return ids[0] if ids else None
    if requested not in ids:
        raise AppError(ErrorCode.PERMISSION_DENIED)
    return requested


class BootstrapService:
    def __init__(self, session: AsyncSession, request: Request, principal: Principal) -> None:
        self.session = session
        self.request = request
        self.principal = principal
        self.registry = get_registry(request.app)

    async def bootstrap(self, requested: uuid.UUID | None) -> BootstrapRead:
        user_id = self.principal.user_id
        profile = found(await get_profile(self.session, user_id))
        memberships = get_memberships(self.request)
        reachable = await acting_organization_ids(self.session, memberships, user_id)
        organizations = await active_organizations(self.session, reachable)
        organization_id = _active(organizations, requested)
        if organization_id is not None:
            organization_id_var.set(str(organization_id))
        access = await self._access(organization_id)
        configuration = await get_configuration(self.request).for_organization(
            self.session, organization_id
        )
        modules = [m for m in self.registry.modules if configuration.module_enabled(m)]
        # A switched-off module's permissions are refused (`module_disabled`), so they aren't held,
        # and one that isn't installed has no endpoints to use them on.
        permissions = {
            code: scope
            for code, scope in access.permissions.items()
            if (module_id := code.partition(".")[0]) in self.registry.modules
            and configuration.module_enabled(module_id)
        }
        branding = BrandingRead(primary_color=None, secondary_color=None)
        if organization_id is not None:
            branding = await branding_of(self.session, organization_id)
        return BootstrapRead(
            user=profile,
            organizations=organizations,
            active_organization_id=organization_id,
            permissions=permissions,
            password_change_required=self.principal.password_change_required,
            mfa_enrollment_required=access.mfa_enrollment_required,
            modules=modules if organization_id is not None else [],
            feature_flags=dict(configuration.flags),
            branding=branding,
        )

    async def _access(self, organization_id: uuid.UUID | None) -> EffectiveAccess:
        """Nothing is permitted without an organization, or while a password change is due."""
        if organization_id is None or self.principal.password_change_required:
            return EffectiveAccess()
        return await effective_access(
            self.session, self.registry, self.principal.user_id, organization_id
        )
