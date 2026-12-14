"""Test doubles for authentication and authorization, until `auth` (P1-09) and `access` (P1-12).

Production registers no authenticator or resolver yet, so every protected route fails closed. Tests
register these instead: the caller is named by a test header, and grants come from an in-memory
table, so permission and isolation rules can be tested route by route.
"""

import uuid
from collections import defaultdict
from dataclasses import dataclass, field

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import Grant
from app.core.security import Principal
from app.shared.registries import ModuleRegistry
from app.shared.services.scope import DataScope

TEST_USER_HEADER = "X-Test-User"


async def header_authenticator(request: Request, _: AsyncSession) -> Principal | None:
    value = request.headers.get(TEST_USER_HEADER)
    return Principal(user_id=uuid.UUID(value)) if value else None


@dataclass
class GrantTable:
    """Role assignments for tests: (user, organization) -> {permission: data scope}."""

    grants: dict[tuple[uuid.UUID, uuid.UUID], dict[str, DataScope]] = field(
        default_factory=lambda: defaultdict(dict)
    )

    def grant(
        self,
        user_id: uuid.UUID,
        organization_id: uuid.UUID,
        *permissions: str,
        scope: DataScope = DataScope.ORGANIZATION,
    ) -> None:
        for permission in permissions:
            self.grants[user_id, organization_id][permission] = scope

    async def resolve(
        self,
        _: AsyncSession,
        principal: Principal,
        organization_id: uuid.UUID,
        permission: str,
    ) -> Grant | None:
        scope = self.grants.get((principal.user_id, organization_id), {}).get(permission)
        return Grant(permission, scope) if scope is not None else None


def install(registry: ModuleRegistry, grants: GrantTable) -> ModuleRegistry:
    registry.set_authenticator(header_authenticator)
    registry.set_permission_resolver(grants.resolve)
    return registry


@dataclass(frozen=True)
class Caller:
    """A synthetic user acting in one organization. `headers` authenticate the test request."""

    user_id: uuid.UUID
    organization_id: uuid.UUID

    @property
    def headers(self) -> dict[str, str]:
        return {TEST_USER_HEADER: str(self.user_id), "X-Organization-ID": str(self.organization_id)}


def caller_with(
    grants: GrantTable,
    organization_id: uuid.UUID,
    *permissions: str,
    scope: DataScope = DataScope.ORGANIZATION,
) -> Caller:
    """A new synthetic user holding `permissions` in one organization."""
    caller = Caller(uuid.uuid7(), organization_id)
    grants.grant(caller.user_id, organization_id, *permissions, scope=scope)
    return caller
