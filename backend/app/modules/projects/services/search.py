"""Projects in global search (D-094): those the caller's own list shows."""

from collections.abc import Sequence
from typing import Any, Final

from sqlalchemy import Select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import Caller
from app.modules.projects.models import PROJECT, Project
from app.modules.projects.permissions import VIEW
from app.modules.projects.services.access import ProjectDesk
from app.shared.registries import ModuleRegistry
from app.shared.services.search import Found, SearchSource


async def _visible(
    session: AsyncSession, registry: ModuleRegistry, caller: Caller
) -> Select[Any] | None:
    if await caller.grant_for(VIEW) is None:
        return None
    desk = ProjectDesk(session, registry, caller)
    return desk.projects.scoped(await desk.reached(VIEW))


async def _describe(_: AsyncSession, found: Sequence[Project]) -> list[Found]:
    return [Found.plain(each.name, each.number) for each in found]


SOURCES: Final = (
    SearchSource(PROJECT, "/projects/{id}", Project.id, Project.search_text, _visible, _describe),
)
