"""What every command works with: settings, one database session, the modules, an operator."""

import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.database import create_engine, create_session_factory
from app.core.permissions import AccessContext, Grant
from app.core.security import Principal
from app.main import build_registry
from app.shared.registries import ModuleRegistry
from app.shared.services.membership import Memberships
from app.shared.services.scope import DataScope

# Stands for "no organization yet" where a service needs one but the action spans all of them.
NO_ORGANIZATION: Final = uuid.UUID(int=0)


@dataclass(frozen=True)
class Operator:
    """Whom a command acts as: the bootstrap acts as nobody yet, the seed as a super admin.

    Its access is group-wide for every permission. The audit trail records the changes as made
    by the system, since no one signed in.
    """

    user_id: uuid.UUID

    def access(self, organization_id: uuid.UUID, permission: str) -> AccessContext:
        async def every_permission(other: str) -> Grant | None:
            return Grant(other, DataScope.ALL)

        grant = Grant(permission, DataScope.ALL)
        principal = Principal(user_id=self.user_id)
        return AccessContext(principal, organization_id, grant, every_permission)


SYSTEM: Final = Operator(NO_ORGANIZATION)


@dataclass(frozen=True)
class Runtime:
    settings: Settings
    session: AsyncSession
    registry: ModuleRegistry

    @property
    def memberships(self) -> Memberships:
        return Memberships(
            tuple(self.registry.membership_queries), self.registry.placement_provider
        )


@asynccontextmanager
async def open_runtime(settings: Settings) -> AsyncIterator[Runtime]:
    engine = create_engine(settings)
    try:
        async with create_session_factory(engine)() as session:
            yield Runtime(settings, session, build_registry())
    finally:
        await engine.dispose()
