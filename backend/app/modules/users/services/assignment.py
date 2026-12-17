"""Putting somebody in charge of a record, such as a document or a customer (D-092, D-121)."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import Caller
from app.modules.users.enums import UserStatus, UserType
from app.modules.users.models import User
from app.shared.registries import ModuleRegistry
from app.shared.services.coverage import covers
from app.shared.services.membership import Memberships


async def may_take(
    session: AsyncSession,
    registry: ModuleRegistry,
    caller: Caller,
    permission: str,
    user_id: uuid.UUID,
) -> bool:
    """Whether the account is an active internal one, belongs to the caller's organization, and is
    covered by the caller's grant of `permission`: nobody gives a record to somebody whose records
    they couldn't change."""
    members = Memberships(tuple(registry.membership_queries), registry.placement_provider)
    statement = select(User.id).where(
        User.id == user_id,
        User.status == UserStatus.ACTIVE,
        User.user_type == UserType.INTERNAL,
        members.members_of(caller.organization_id, User.id),
        await covers(registry, caller, permission, User.id),
    )
    return (await session.execute(statement)).scalar_one_or_none() is not None
