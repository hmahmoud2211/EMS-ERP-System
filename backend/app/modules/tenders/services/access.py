"""Who sees and changes which tenders (D-129, PERMISSIONS §3).

A tender is its owner's. A caller sees one when their `tenders.view` covers the owner, and changes
it when the permission for that covers them too. What the caller can't see is `404`; what they see
but may not change is `403`.
"""

import uuid

from sqlalchemy import ColumnElement
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, ErrorCode
from app.core.permissions import Caller
from app.modules.tenders import permissions
from app.modules.tenders.models import Tender, TenderDeadline
from app.shared.registries import ModuleRegistry
from app.shared.repositories.records import RecordRepository
from app.shared.services.coverage import covers
from app.shared.services.query import ListQuery, Page, paginate
from app.shared.services.records import found
from app.shared.services.versioning import ensure_version


class TenderDesk:
    """The caller's tenders, for the module's services."""

    def __init__(self, session: AsyncSession, registry: ModuleRegistry, caller: Caller) -> None:
        self.session = session
        self.registry = registry
        self.caller = caller
        self.organization_id = caller.organization_id
        self.user_id = caller.principal.user_id
        self.tenders = RecordRepository(session, Tender, self.organization_id)
        self.deadlines = RecordRepository(session, TenderDeadline, self.organization_id)

    async def owned(self, permission: str) -> ColumnElement[bool]:
        """Those whose owner the caller's grant of the permission covers."""
        return await covers(self.registry, self.caller, permission, Tender.owner_user_id)

    async def page(self, query: ListQuery) -> Page[Tender]:
        statement = self.tenders.scoped(await self.owned(permissions.VIEW))
        return await paginate(self.session, statement, query)

    async def seen(self, tender_id: uuid.UUID) -> Tender | None:
        return await self.tenders.one(Tender.id == tender_id, await self.owned(permissions.VIEW))

    async def to_read(self, tender_id: uuid.UUID) -> Tender:
        return found(await self.seen(tender_id))

    async def may(self, permission: str, tender_id: uuid.UUID) -> bool:
        return await self.tenders.any(Tender.id == tender_id, await self.owned(permission))

    async def to_change(
        self, tender_id: uuid.UUID, permission: str, version: int | None = None
    ) -> Tender:
        """Locked, and still at the version the caller read."""
        await self.to_read(tender_id)
        tender = found(await self.tenders.get(tender_id, lock=True))
        if not await self.may(permission, tender_id):
            raise AppError(ErrorCode.PERMISSION_DENIED)
        if version is not None:
            ensure_version(tender.version, version)
        return tender
