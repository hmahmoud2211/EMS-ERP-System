"""Contracts keep documents of the library (D-125, D-130): the signed contract, its annexes, and
the customer's letters. Whoever sees a contract sees its documents, as the documents module decides,
and `contracts.update` over its owner links and unlinks them."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import Caller
from app.modules.contracts import permissions
from app.modules.contracts.models import CONTRACT
from app.modules.contracts.services.access import ContractDesk
from app.shared.registries import ModuleRegistry
from app.shared.services.linked_records import LinkTarget


def link_targets(registry: ModuleRegistry) -> tuple[LinkTarget, ...]:
    async def reads(session: AsyncSession, caller: Caller, record_id: uuid.UUID) -> bool:
        return await ContractDesk(session, registry, caller).seen(record_id) is not None

    async def changes(session: AsyncSession, caller: Caller, record_id: uuid.UUID) -> bool:
        desk = ContractDesk(session, registry, caller)
        if await desk.contracts.get(record_id, lock=True) is None:
            return False
        return await desk.may(permissions.UPDATE, record_id)

    return (LinkTarget(CONTRACT, reads, changes),)
