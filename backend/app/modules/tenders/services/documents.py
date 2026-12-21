"""Tenders keep documents of the library (D-125, D-129): the issuer's documents, the clarifications,
and the offers. Whoever sees a tender sees its documents, as the documents module decides, and
`tenders.documents.manage` over its owner links and unlinks them."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import Caller
from app.modules.tenders import permissions
from app.modules.tenders.models import TENDER
from app.modules.tenders.services.access import TenderDesk
from app.shared.registries import ModuleRegistry
from app.shared.services.linked_records import LinkTarget


def link_targets(registry: ModuleRegistry) -> tuple[LinkTarget, ...]:
    async def reads(session: AsyncSession, caller: Caller, record_id: uuid.UUID) -> bool:
        return await TenderDesk(session, registry, caller).seen(record_id) is not None

    async def changes(session: AsyncSession, caller: Caller, record_id: uuid.UUID) -> bool:
        desk = TenderDesk(session, registry, caller)
        if await desk.tenders.get(record_id, lock=True) is None:
            return False
        return await desk.may(permissions.DOCUMENTS_MANAGE, record_id)

    return (LinkTarget(TENDER, reads, changes),)
