"""Test doubles for authentication and authorization, for module tests (D-057).

The caller is named by a test header and grants come from an in-memory table, so permission and
isolation rules can be tested route by route without signing in. The `auth` module's own tests use
real tokens, and the `access` module's tests also use the real resolver (`access_client`).

The header authenticator creates the caller's synthetic account on first use, because records name
their authors (`created_by_id`, D-066). Callers count as just signed in, which satisfies step-up;
`STALE_AUTHENTICATION` makes a request look as if the caller signed in an hour ago.
"""

import uuid
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

from fastapi import Request
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import Grant
from app.core.security import Principal
from app.modules.users.interface import User
from app.shared.registries import ModuleRegistry
from app.shared.services.scope import DataScope, Reach

TEST_USER_HEADER = "X-Test-User"
_STALE_HEADER = "X-Test-Stale-Authentication"
STALE_AUTHENTICATION = {_STALE_HEADER: "1"}


async def ensure_test_user(session: AsyncSession, user_id: uuid.UUID) -> None:
    """A synthetic account with this id, if there is none yet. It has no password."""
    statement = (
        insert(User)
        .values(
            id=user_id,
            email=f"test-user-{user_id}@example.test",
            display_name="Synthetic test user",
        )
        .on_conflict_do_nothing(index_elements=["id"])
    )
    await session.execute(statement)


async def header_authenticator(request: Request, session: AsyncSession) -> Principal | None:
    value = request.headers.get(TEST_USER_HEADER)
    if not value:
        return None
    user_id = uuid.UUID(value)
    await ensure_test_user(session, user_id)
    ago = timedelta(hours=1) if request.headers.get(_STALE_HEADER) else timedelta()
    return Principal(user_id=user_id, authenticated_at=datetime.now(UTC) - ago)


@dataclass
class GrantTable:
    """Role assignments for tests: (user, organization) -> {permission: grant}."""

    grants: dict[tuple[uuid.UUID, uuid.UUID], dict[str, Grant]] = field(
        default_factory=lambda: defaultdict(dict)
    )

    def grant(
        self,
        user_id: uuid.UUID,
        organization_id: uuid.UUID,
        *permissions: str,
        scope: DataScope = DataScope.ORGANIZATION,
        reach: Reach | None = None,
    ) -> None:
        """A scope narrower than the organization covers `reach`, and nothing without one."""
        for permission in permissions:
            self.grants[user_id, organization_id][permission] = Grant(permission, scope, reach)

    async def resolve(
        self,
        _: AsyncSession,
        principal: Principal,
        organization_id: uuid.UUID,
        permission: str,
    ) -> Grant | None:
        return self.grants.get((principal.user_id, organization_id), {}).get(permission)


def install(registry: ModuleRegistry, grants: GrantTable) -> ModuleRegistry:
    """The header authenticator, and the grant table in place of the `access` resolver."""
    registry.set_authenticator(header_authenticator)
    registry.permission_resolver = grants.resolve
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
