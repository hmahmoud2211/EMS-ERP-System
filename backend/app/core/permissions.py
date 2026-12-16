"""The authorization contract (ARCHITECTURE §6.1, PERMISSIONS §1, API_CONVENTIONS §17).

Every route under /api/v1 declares exactly one access rule as a dependency:

- `require_permission("module.resource.action")`: a permission in the active organization
  (`X-Organization-ID`). The route receives an AccessContext with the grant's data scope.
- `require_authenticated`: any signed-in user, for self-service routes such as /me.
- `require_membership("module")`: any member of the active organization, on their own records in
  a module that is on there, such as their notifications (D-091).
- `public_access`: no authentication, for routes such as /auth/login.

Sensitive actions add `require_recent_authentication` beside their rule (step-up, SECURITY §3.7).

The access module registers the resolver that turns role assignments into grants (P1-12). Without
one, every permission check is denied: the API fails closed. A resolver may also refuse the caller
outright, for example `403 mfa_enrollment_required` while a role's MFA requirement is unmet.

A permission of a module that can be switched off (a `module.<id>` flag) also needs the module to be
on in the organization; otherwise `403 module_disabled` (MODULE_REGISTRY §1, D-074).

Once the caller passes, the authenticated rules claim the request's `Idempotency-Key`, which
may answer with a stored response instead (API_CONVENTIONS §9, D-087).
"""

import re
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from typing import Annotated, Any, Protocol

from fastapi import Depends, Header, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import DbSession
from app.core.exceptions import AppError, ErrorCode
from app.core.request_context import organization_id_var
from app.core.resources import Resources
from app.core.security import CurrentPrincipal, Principal
from app.shared.registries import get_registry
from app.shared.services.configuration import get_configuration
from app.shared.services.idempotency import claim_idempotency_key
from app.shared.services.membership import get_memberships
from app.shared.services.scope import DataScope, OrgScope, Reach

_PERMISSION_CODE = re.compile(r"[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*){1,2}")


@dataclass(frozen=True)
class PermissionDefinition:
    """A permission a module declares (PERMISSIONS §2). Synced to the database by `access`.

    Its description, in each language, is `permissions.<code>` in the module's catalogs.
    `sensitive` marks confidential data or dangerous actions (PERMISSIONS §4); `scoped` is False
    when a data scope means nothing for it, such as reading the permission catalogue.
    """

    code: str
    sensitive: bool = False
    scoped: bool = True

    def __post_init__(self) -> None:
        if not _PERMISSION_CODE.fullmatch(self.code):
            msg = f"Permission code {self.code!r} must look like module[.resource].action"
            raise ValueError(msg)


@dataclass(frozen=True)
class Grant:
    """A permission the caller holds in the active organization, with its data scope.

    `reach` names what a scope narrower than the organization covers (D-072).
    """

    permission: str
    scope: DataScope
    reach: Reach | None = None


# Returns the caller's grant for one permission in one organization, or None if not granted.
type PermissionResolver = Callable[
    [AsyncSession, Principal, uuid.UUID, str], Awaitable[Grant | None]
]


# Resolves another permission for the same caller and organization, e.g. a field permission.
type GrantLookup = Callable[[str], Awaitable[Grant | None]]


async def _no_other_grants(_: str) -> Grant | None:
    return None


class Caller(Protocol):
    """An `AccessContext` or a `Member`: who is asking, in which organization, for code that looks
    up the grants it needs itself."""

    @property
    def principal(self) -> Principal: ...

    @property
    def organization_id(self) -> uuid.UUID: ...

    async def grant_for(self, permission: str) -> Grant | None: ...


@dataclass(frozen=True)
class AccessContext:
    principal: Principal
    organization_id: uuid.UUID
    grant: Grant
    lookup: GrantLookup = _no_other_grants

    @property
    def scope(self) -> OrgScope:
        return OrgScope(self.organization_id, self.grant.scope, self.grant.reach)

    async def grant_for(self, permission: str) -> Grant | None:
        """The caller's grant of another permission in the same organization, if any."""
        if permission == self.grant.permission:
            return self.grant
        return await self.lookup(permission)

    async def acting_under(self, permission: str) -> AccessContext:
        """The same caller under another permission, for a request that also does what that one
        guards: `403 permission_denied` without it."""
        grant = await self.grant_for(permission)
        if grant is None:
            raise AppError(ErrorCode.PERMISSION_DENIED)
        return replace(self, grant=grant)


async def get_active_organization_id(
    x_organization_id: Annotated[
        uuid.UUID | None,
        Header(
            alias="X-Organization-ID", description="The active organization (API_CONVENTIONS §8)"
        ),
    ] = None,
) -> uuid.UUID:
    if x_organization_id is None:
        raise AppError(ErrorCode.ORGANIZATION_CONTEXT_REQUIRED)
    organization_id_var.set(str(x_organization_id))
    return x_organization_id


ActiveOrganizationId = Annotated[uuid.UUID, Depends(get_active_organization_id)]


def _grant_lookup(
    request: Request, session: AsyncSession, principal: Principal, organization_id: uuid.UUID
) -> GrantLookup:
    """The caller's grants in the organization. Without a resolver there are none."""
    resolver = get_registry(request.app).permission_resolver

    async def lookup(permission: str) -> Grant | None:
        if resolver is None:
            return None
        grant = await resolver(session, principal, organization_id, permission)
        return grant if grant is not None and grant.permission == permission else None

    return lookup


class AccessRule:
    """Base of the dependencies that declare who may call a route."""

    def openapi_extension(self) -> dict[str, Any]:
        raise NotImplementedError


@dataclass(frozen=True)
class RequirePermission(AccessRule):
    permission: str

    async def __call__(
        self,
        request: Request,
        session: DbSession,
        principal: CurrentPrincipal,
        organization_id: ActiveOrganizationId,
    ) -> AccessContext:
        if principal.password_change_required:
            raise AppError(ErrorCode.PASSWORD_CHANGE_REQUIRED)
        lookup = _grant_lookup(request, session, principal, organization_id)
        grant = await lookup(self.permission)
        if grant is None:
            raise AppError(ErrorCode.PERMISSION_DENIED)
        module_id = self.permission.partition(".")[0]
        configuration = get_configuration(request)
        if configuration.gates(module_id):
            current = await configuration.for_organization(session, organization_id)
            if not current.module_enabled(module_id):
                raise AppError(ErrorCode.MODULE_DISABLED)
        # Only an authorized caller learns whether the request already ran.
        await claim_idempotency_key(request, session, principal.user_id)
        return AccessContext(principal, organization_id, grant, lookup)

    def openapi_extension(self) -> dict[str, Any]:
        return {"x-permissions": [self.permission]}


class RequireAuthenticated(AccessRule):
    async def __call__(
        self, request: Request, session: DbSession, principal: CurrentPrincipal
    ) -> Principal:
        await claim_idempotency_key(request, session, principal.user_id)
        return principal

    def openapi_extension(self) -> dict[str, Any]:
        return {"x-access": "authenticated"}


@dataclass(frozen=True)
class Member:
    """A caller who belongs to the active organization, acting on their own records."""

    principal: Principal
    organization_id: uuid.UUID
    lookup: GrantLookup = _no_other_grants

    async def grant_for(self, permission: str) -> Grant | None:
        """The caller's grant of a permission in the organization, for records of other modules
        whose own rules decide, such as the owner of a file (D-092)."""
        return await self.lookup(permission)


@dataclass(frozen=True)
class RequireMembership(AccessRule):
    """A user's own records in a module, such as their notifications (D-091): any member of the
    active organization may call it, with no permission, while the module is on there. They are
    organization data, so a required password change comes first, as for a permission."""

    module_id: str

    async def __call__(
        self,
        request: Request,
        session: DbSession,
        principal: CurrentPrincipal,
        organization_id: ActiveOrganizationId,
    ) -> Member:
        if principal.password_change_required:
            raise AppError(ErrorCode.PASSWORD_CHANGE_REQUIRED)
        memberships = get_memberships(request)
        if not await memberships.members_among(session, organization_id, [principal.user_id]):
            raise AppError(ErrorCode.PERMISSION_DENIED)
        configuration = get_configuration(request)
        if configuration.gates(self.module_id):
            current = await configuration.for_organization(session, organization_id)
            if not current.module_enabled(self.module_id):
                raise AppError(ErrorCode.MODULE_DISABLED)
        await claim_idempotency_key(request, session, principal.user_id)
        lookup = _grant_lookup(request, session, principal, organization_id)
        return Member(principal, organization_id, lookup)

    def openapi_extension(self) -> dict[str, Any]:
        return {"x-access": "member", "x-module": self.module_id}


class PublicAccess(AccessRule):
    async def __call__(self) -> None:
        return None

    def openapi_extension(self) -> dict[str, Any]:
        return {"x-access": "public"}


class RequireRecentAuthentication:
    """Step-up: the caller signed in or re-authenticated within `AUTH_STEP_UP_MINUTES`.

    Not an access rule: a route still declares one, and adds this beside it. The client answers
    `403 reauthentication_required` by asking for the password or a code (`/auth/reauthenticate`).
    """

    async def __call__(self, principal: CurrentPrincipal, resources: Resources) -> None:
        window = timedelta(minutes=resources.settings.auth_step_up_minutes)
        authenticated_at = principal.authenticated_at
        if authenticated_at is None or datetime.now(UTC) - authenticated_at > window:
            raise AppError(ErrorCode.REAUTHENTICATION_REQUIRED)


def require_permission(permission: str) -> RequirePermission:
    return RequirePermission(permission)


def require_membership(module_id: str) -> RequireMembership:
    return RequireMembership(module_id)


require_authenticated = RequireAuthenticated()
public_access = PublicAccess()
require_recent_authentication = RequireRecentAuthentication()
