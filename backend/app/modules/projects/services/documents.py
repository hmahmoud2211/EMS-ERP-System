"""Projects keep documents of the library (D-125, D-135). Whoever sees a project sees its
documents, as the documents module decides, and `projects.update` over it links and unlinks them."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import Caller
from app.modules.projects import permissions
from app.modules.projects.models import PROJECT
from app.modules.projects.services.access import ProjectDesk
from app.shared.registries import ModuleRegistry
from app.shared.services.linked_records import LinkTarget


def link_targets(registry: ModuleRegistry) -> tuple[LinkTarget, ...]:
    async def reads(session: AsyncSession, caller: Caller, record_id: uuid.UUID) -> bool:
        return await ProjectDesk(session, registry, caller).seen(record_id) is not None

    async def changes(session: AsyncSession, caller: Caller, record_id: uuid.UUID) -> bool:
        desk = ProjectDesk(session, registry, caller)
        if await desk.projects.get(record_id, lock=True) is None:
            return False
        return await desk.may(permissions.UPDATE, record_id)

    return (LinkTarget(PROJECT, reads, changes),)
