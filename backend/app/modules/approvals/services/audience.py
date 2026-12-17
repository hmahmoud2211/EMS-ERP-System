"""Whom a request type is offered to (D-111): everyone, or those who work in one department and the
departments under it. Who is offered one is asked when they choose it, and when they first send it:
a returned request goes back whoever it has been for since."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import Caller
from app.shared.registries import ModuleRegistry
from app.shared.services.placement import department_path_of


async def path_of(session: AsyncSession, registry: ModuleRegistry, caller: Caller) -> str | None:
    """Where the caller works, for `RequestRepository.available`."""
    return await department_path_of(
        registry.placement_provider, session, caller.organization_id, caller.principal.user_id
    )
