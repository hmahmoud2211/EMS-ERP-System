"""Customers and opportunities keep documents of the library (D-125).

Whoever sees a customer or an opportunity sees its documents, as the documents module decides. Who
may link and unlink them is whoever may change the record, so a sales engineer looks after the
documents of their own customers. A record that keeps documents isn't deleted.
"""

import uuid
from collections.abc import Callable
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, ErrorCode
from app.core.permissions import Caller
from app.modules.crm import permissions
from app.modules.crm.models import CUSTOMER, OPPORTUNITY, Customer, Opportunity
from app.modules.crm.services.access import CrmDesk, OwnedRecords
from app.modules.documents.interface import has_documents
from app.shared.registries import ModuleRegistry
from app.shared.services.linked_records import LinkTarget


class _Records:
    """One kind of the CRM's records, as the documents module asks about them."""

    def __init__(
        self, registry: ModuleRegistry, pick: Callable[[CrmDesk], OwnedRecords[Any]]
    ) -> None:
        self.registry = registry
        self.pick = pick

    async def reads(self, session: AsyncSession, caller: Caller, record_id: uuid.UUID) -> bool:
        records = self.pick(CrmDesk(session, self.registry, caller))
        return await records.seen(record_id) is not None

    async def changes(self, session: AsyncSession, caller: Caller, record_id: uuid.UUID) -> bool:
        records = self.pick(CrmDesk(session, self.registry, caller))
        if await records.repository.get(record_id, lock=True) is None:
            return False
        return await records.may(permissions.UPDATE, record_id)


def link_targets(registry: ModuleRegistry) -> tuple[LinkTarget, ...]:
    customers = _Records(registry, lambda desk: desk.customers)
    opportunities = _Records(registry, lambda desk: desk.opportunities)
    return (
        LinkTarget(CUSTOMER, customers.reads, customers.changes),
        LinkTarget(OPPORTUNITY, opportunities.reads, opportunities.changes),
    )


async def refuse_with_documents(
    session: AsyncSession, record: Customer | Opportunity, record_type: str
) -> None:
    """`409 record_in_use` while documents are linked to the record: unlink them, or deactivate
    it. Its lock keeps new links waiting."""
    if await has_documents(session, record.organization_id, record_type, record.id):
        raise AppError(ErrorCode.RECORD_IN_USE)
