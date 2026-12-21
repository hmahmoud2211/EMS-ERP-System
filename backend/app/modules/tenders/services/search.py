"""Tenders in global search (D-094): those the caller's own list shows."""

from collections.abc import Sequence
from typing import Any, Final

from sqlalchemy import Select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import Caller
from app.modules.tenders.models import TENDER, Tender
from app.modules.tenders.permissions import VIEW
from app.modules.tenders.services.access import TenderDesk
from app.shared.registries import ModuleRegistry
from app.shared.services.search import Found, SearchSource


async def _visible(
    session: AsyncSession, registry: ModuleRegistry, caller: Caller
) -> Select[Any] | None:
    if await caller.grant_for(VIEW) is None:
        return None
    desk = TenderDesk(session, registry, caller)
    return desk.tenders.scoped(await desk.owned(VIEW))


async def _describe(_: AsyncSession, found: Sequence[Tender]) -> list[Found]:
    return [Found.plain(each.title, each.number) for each in found]


SOURCES: Final = (
    SearchSource(TENDER, "/tenders/{id}", Tender.id, Tender.search_text, _visible, _describe),
)
