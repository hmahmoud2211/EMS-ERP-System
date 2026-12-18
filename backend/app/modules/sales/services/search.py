"""Quotations in global search (D-094): those the caller's own list shows."""

from collections.abc import Sequence
from typing import Any, Final

from sqlalchemy import Select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import Caller
from app.modules.sales.models import QUOTATION, Quotation
from app.modules.sales.permissions import VIEW
from app.modules.sales.services.access import SalesDesk
from app.shared.registries import ModuleRegistry
from app.shared.services.search import Found, SearchSource


async def _visible(
    session: AsyncSession, registry: ModuleRegistry, caller: Caller
) -> Select[Any] | None:
    if await caller.grant_for(VIEW) is None:
        return None
    desk = SalesDesk(session, registry, caller)
    return desk.quotations.scoped(await desk.owned(VIEW))


async def _describe(_: AsyncSession, found: Sequence[Quotation]) -> list[Found]:
    return [Found.plain(each.title, each.number) for each in found]


SOURCES: Final = (
    SearchSource(
        QUOTATION,
        "/sales/quotations/{id}",
        Quotation.id,
        Quotation.search_text,
        _visible,
        _describe,
    ),
)
