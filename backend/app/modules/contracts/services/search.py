"""Contracts in global search (D-094): those the caller's own list shows."""

from collections.abc import Sequence
from typing import Any, Final

from sqlalchemy import Select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import Caller
from app.modules.contracts.models import CONTRACT, Contract
from app.modules.contracts.permissions import VIEW
from app.modules.contracts.services.access import ContractDesk
from app.shared.registries import ModuleRegistry
from app.shared.services.search import Found, SearchSource


async def _visible(
    session: AsyncSession, registry: ModuleRegistry, caller: Caller
) -> Select[Any] | None:
    if await caller.grant_for(VIEW) is None:
        return None
    desk = ContractDesk(session, registry, caller)
    return desk.contracts.scoped(await desk.owned(VIEW))


async def _describe(_: AsyncSession, found: Sequence[Contract]) -> list[Found]:
    return [Found.plain(each.title, each.number) for each in found]


SOURCES: Final = (
    SearchSource(
        CONTRACT, "/contracts/{id}", Contract.id, Contract.search_text, _visible, _describe
    ),
)
